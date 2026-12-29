/*
 * Stats page: three sections behind one switch, each from its own API endpoint.
 * - gaps: draws since each number last appeared (GET stats/gaps/)
 * - shape: sum, odd/even, low/high and numbers in a row (GET stats/summary/)
 * - pairs: how often each pair was drawn together (GET stats/pairs/)
 * Only the chosen section is loaded. Filters: era for all three, last N draws for
 * shape and pairs, include the bonus number for gaps.
 */
(
	function ()
	{
		"use strict";
		// What each section can be filtered by (matches the API parameters).
		var USES_BONUS = {gaps: true,
						  pairs: false,
						  shape: false};
		var USES_LAST = {gaps: false,
						 pairs: true,
						 shape: true};
		// Colours: --accent and --bonus in css/app.css.
		var ACCENT = "#2F5D8A";
		var ACCENT_HOVER = "#24486B";
		var EXPECTED = "#B7791F";


		/*
		 * A chance as "1.5% (1 in 66)"; very small ones only as "1 in 1,234".
		 */
		function
		chanceText(chance)
		{
			var oneIn = Math.round(1 / chance).toLocaleString("en-CA");
			if (chance < 0.001)
			{
				return "1 in " + oneIn;
			}

			return (chance * 100).toFixed(1) + "% (1 in " + oneIn + ")";
		}


		/*
		 * One value per number from the API rows, e.g. pluck(rows, "draws_since").
		 */
		function
		pluck(rows,
			  key)
		{
			return rows.map(
				function (row)
				{
					return row[key];
				}
			);
		}


		/*
		 * Gaps chart. Series 0: the gold line at the average gap by chance (drawn on
		 * top, so it comes first in Chart.js 2). Series 1: the blue bars.
		 * rows: the API rows, for the tooltips.
		 */
		function
		gapsChart(rows)
		{
			return {
				data: [pluck(rows,
							 "expected_gap"),
					   pluck(rows,
							 "draws_since")],
				datasetOverride: [{backgroundColor: EXPECTED,
								   borderColor: EXPECTED,
								   borderWidth: 2,
								   fill: false,
								   pointRadius: 0,
								   steppedLine: "middle",
								   type: "line"},
								  {backgroundColor: ACCENT,
								   borderWidth: 0,
								   hoverBackgroundColor: ACCENT_HOVER,
								   type: "bar"}],
				labels: pluck(rows,
							  "number"),
				options: {
					legend: {display: false},
					scales: {
						// autoSkip: false shows all numbers.
						xAxes: [{scaleLabel: {display: true,
											  labelString: "Number"},
								 ticks: {autoSkip: false,
										 fontSize: 10,
										 maxRotation: 0}}],
						yAxes: [{scaleLabel: {display: true,
											  labelString: "Draws since last seen"},
								 ticks: {beginAtZero: true}}]
					},
					tooltips: {
						callbacks: {
							label: function (item)
							{
								var row = rows[item.index];
								if (item.datasetIndex === 0)
								{
									return "Average gap by chance: " + row.expected_gap.toFixed(1) + " draws";
								}

								if (row.draws_since === null)
								{
									return "Not drawn in " + row.possible + " possible draws";
								}

								if (row.draws_since === 0)
								{
									return ["In the newest draw",
											"Longest gap: " + row.longest + " draws"];
								}

								return [row.draws_since + " draws since last seen (" + row.last_seen + ")",
										"Longest gap: " + row.longest + " draws",
										"Chance of a gap this long: " + chanceText(row.chance)];
							},
							title: function (items)
							{
								return "Number " + items[0].xLabel;
							}
						},
						// Last dataset first: the bar above the line.
						itemSort: function (a,
											b)
						{
							return b.datasetIndex - a.datasetIndex;
						},
						// One tooltip per number, even with two datasets.
						mode: "index"
					}
				},
				series: ["Average gap by chance",
						 "Draws since last seen"]
			};
		}


		/*
		 * The number with the least likely current gap, and how often chance alone
		 * gives at least one of the numbers a gap that unlikely:
		 * about 1 - (1 - chance)^count (treating the numbers as independent).
		 */
		function
		longestGap(rows)
		{
			var seen = rows.filter(
				function (row)
				{
					return 0 < row.draws_since;
				}
			);
			var rarest;
			if (!seen.length)
			{
				return null;
			}

			rarest = seen.reduce(
				function (best,
						  row)
				{
					return (row.chance < best.chance) ?
						   row :
						   best;
				}
			);

			return {anyNumber: 1 - Math.pow(1 - rarest.chance,
											rows.length),
					row: rarest};
		}


		angular.module(
			"lottoMax"
		).controller(
			"StatsController",
			[
				"ERAS",
				"LottoMaxApi",
				function (ERAS,
						  LottoMaxApi)
				{
					var vm = this;
					// Only the newest request may update the page (fast clicks).
					var requestId = 0;
					vm.eras = ERAS;
					vm.error = null;
					vm.filters = {era: "",
								  includeBonus: false,
								  last: null};
					vm.gaps = null;
					vm.loading = false;
					vm.result = null;
					// The section switch: "gaps", "shape" or "pairs". The view swaps
					// sections with ng-if (Chart.js 2 cannot size a hidden chart).
					vm.section = "gaps";
					vm.summary = "";
					vm.chanceText = chanceText;


					/*
					 * The API call for the chosen section, with only the filters it takes.
					 */
					function
					request()
					{
						var params = {era: vm.filters.era ||
										   undefined};
						if (USES_BONUS[vm.section])
						{
							params.include_bonus = vm.filters.includeBonus ||
												   undefined;
						}

						if (USES_LAST[vm.section])
						{
							params.last = vm.filters.last ||
										  undefined;
						}

						if (vm.section === "gaps")
						{
							return LottoMaxApi.gaps(params);
						}

						if (vm.section === "shape")
						{
							return LottoMaxApi.summary(params);
						}

						return LottoMaxApi.pairs(params);
					}


					/*
					 * "1–50 era, last 100 draws, bonus number counted", from what the
					 * API actually used (so it always matches what is shown).
					 */
					function
					describe(data)
					{
						var parts = [];
						parts.push(data.era ?
								   "1–" + data.era + " era" :
								   "All eras");
						parts.push(data.last ?
								   "last " + data.draws + " draws" :
								   data.draws.toLocaleString("en-CA") + " draws");
						if (vm.section === "gaps")
						{
							parts.push(data.include_bonus ?
									   "bonus number counted" :
									   "bonus number not counted");
						}

						return parts.join(", ") + ".";
					}


					/*
					 * Build what the chosen section shows from the API response.
					 */
					function
					show(data)
					{
						vm.result = data;
						vm.summary = describe(data);
						if (vm.section === "gaps")
						{
							vm.gaps = {chart: gapsChart(data.numbers),
									   longest: longestGap(data.numbers),
									   neverSeen: data.numbers.filter(
										   function (row)
										   {
											   return row.draws_since === null;
										   }
									   ).map(
										   function (row)
										   {
											   return row.number;
										   }
									   )};
						}
					}


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						vm.loading = true;
						vm.result = null;
						request().then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return ;
								}

								show(data);
							},
							function
							errorCallback(message)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.error = message;
							}
						).finally(
							function ()
							{
								if (id === requestId)
								{
									vm.loading = false;
								}
							}
						);
					}


					vm.apply = function ()
					{
						load();
					};


					vm.reset = function ()
					{
						vm.filters = {era: "",
									  includeBonus: false,
									  last: null};
						load();
					};


					/*
					 * The switch: show another section (the filters are kept).
					 */
					vm.show = function (section)
					{
						if (section === vm.section)
						{
							return ;
						}

						vm.section = section;
						load();
					};


					vm.usesBonus = function ()
					{
						return USES_BONUS[vm.section];
					};


					vm.usesLast = function ()
					{
						return USES_LAST[vm.section];
					};


					load();
				}
			]
		);
	}
)();
