/*
 * Frequency page: how often each number was drawn (GET stats/frequency/).
 * Two charts, each with a gold "expected" line that can be hidden:
 * - ratio: count / expected, fair across the 1–49, 1–50 and 1–52 eras (line at 1.0)
 * - count: times drawn (line at the expected count)
 * Filters: era, last N draws, include the bonus number.
 */
(
	function ()
	{
		"use strict";
		// Colours: --accent and --bonus in css/app.css.
		var ACCENT = "#2F5D8A";
		var ACCENT_HOVER = "#24486B";
		var EXPECTED = "#B7791F";


		/*
		 * Chart.js 2 options shared by both charts (angular-chart.js passes them through).
		 */
		function
		chartOptions(yLabel,
					 tooltipLabel)
		{
			return {
				legend: {display: false},
				scales: {
					// autoSkip: false shows all 52 numbers.
					xAxes: [{scaleLabel: {display: true,
										  labelString: "Number"},
							 ticks: {autoSkip: false,
									 fontSize: 10,
									 maxRotation: 0}}],
					yAxes: [{scaleLabel: {display: true,
										  labelString: yLabel},
							 ticks: {beginAtZero: true}}]
				},
				tooltips: {
					callbacks: {
						label: tooltipLabel,
						title: function (items)
						{
							return "Number " + items[0].xLabel;
						}
					},
					// Last dataset first: the bar above the expected line.
					itemSort: function (a,
										b)
					{
						return b.datasetIndex - a.datasetIndex;
					},
					// One tooltip per number, even with two datasets.
					mode: "index"
				}
			};
		}


		/*
		 * Series 0: the gold expected line. Series 1: the blue bars.
		 * Chart.js 2 draws the first dataset on top, so the line comes first.
		 * hidden: true hides the line and drops it from the tooltip.
		 */
		function
		datasetOverride()
		{
			return [{backgroundColor: EXPECTED,
					 borderColor: EXPECTED,
					 borderWidth: 2,
					 fill: false,
					 hidden: false,
					 pointRadius: 0,
					 steppedLine: "middle",
					 type: "line"},
					{backgroundColor: ACCENT,
					 borderWidth: 0,
					 hoverBackgroundColor: ACCENT_HOVER,
					 type: "bar"}];
		}


		/*
		 * One value per number from the API rows, e.g. pluck(rows, "count").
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
		 * Where a number's ratio usually lands by chance alone: 1 plus or minus two
		 * standard deviations of its count, divided by its expected count. p is the
		 * number's average chance per draw (expected / opportunities):
		 * 1 ± 2 × √(opportunities × p × (1 − p)) / expected.
		 */
		function
		normalRange(row)
		{
			var chance = row.expected / row.opportunities;
			var spread = 2 * Math.sqrt(row.opportunities * chance * (1 - chance)) / row.expected;

			return {high: 1 + spread,
					low: Math.max(0,
								  1 - spread)};
		}


		/*
		 * Live numbers for the "How is this calculated?" panel: number 1 as the worked
		 * example, its normal range, and the numbers outside their own normal range.
		 */
		function
		explanation(data)
		{
			var example = data.numbers[0];
			var outside = data.numbers.filter(
				function (row)
				{
					var range = normalRange(row);

					return row.ratio < range.low ||
						   range.high < row.ratio;
				}
			);

			return {example: example,
					expectedOutside: Math.round(data.numbers.length / 20),
					outside: outside,
					picks: data.include_bonus ?
						   8 :
						   7,
					range: normalRange(example)};
		}


		angular.module(
			"lottoMax"
		).controller(
			"FrequencyController",
			[
				"ERAS",
				"LottoMaxApi",
				"PROBABILITY_URL",
				function (ERAS,
						  LottoMaxApi,
						  PROBABILITY_URL)
				{
					var vm = this;
					// Only the newest request may update the page (fast clicks).
					var requestId = 0;
					// The chart switch: "ratio" (compared with chance) or "count" (times drawn).
					// The view swaps charts with ng-if: Chart.js 2 cannot size a chart
					// created inside a hidden (ng-show) element.
					vm.chart = "ratio";
					vm.eras = ERAS;
					vm.error = null;
					vm.explain = null;
					vm.filters = {era: "",
								  includeBonus: false,
								  last: null};
					vm.labels = [];
					vm.loading = false;
					vm.lowSample = [];
					vm.probabilityUrl = PROBABILITY_URL;
					vm.result = null;
					vm.showExpected = true;
					vm.summary = "";


					/*
					 * The row behind a tooltip item (same order as vm.labels).
					 */
					function
					rowFor(item)
					{
						return vm.result.numbers[item.index];
					}


					vm.ratio = {
						data: [],
						datasetOverride: datasetOverride(),
						options: chartOptions(
							"Ratio (1.0 = as chance predicts)",
							function (item)
							{
								var row = rowFor(item);
								var text;
								if (item.datasetIndex === 0)
								{
									return "Expected 1.0";
								}

								text = "Ratio " + row.ratio +
									   " (drawn " + row.count +
									   " times, expected " + row.expected.toFixed(1) + ")";
								if (row.low_sample)
								{
									text += ", too few draws to judge";
								}

								return text;
							}
						),
						series: ["Expected",
								 "Ratio"]
					};
					vm.count = {
						data: [],
						datasetOverride: datasetOverride(),
						options: chartOptions(
							"Times drawn",
							function (item)
							{
								var row = rowFor(item);
								if (item.datasetIndex === 0)
								{
									return "Expected " + row.expected.toFixed(1) +
										   " (could be drawn in " + row.opportunities + " draws)";
								}

								return "Drawn " + row.count + " times";
							}
						),
						series: ["Expected",
								 "Drawn"]
					};


					/*
					 * "1–50 era, last 100 draws, bonus number counted", from what the
					 * API actually used (so it always matches the charts).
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
						parts.push(data.include_bonus ?
								   "bonus number counted" :
								   "bonus number not counted");

						return parts.join(", ") + ".";
					}


					function
					show(data)
					{
						var numbers = data.numbers;
						vm.result = data;
						vm.summary = describe(data);
						vm.explain = data.draws ?
									 explanation(data) :
									 null;
						vm.labels = pluck(numbers,
										  "number");
						vm.lowSample = numbers.filter(
							function (row)
							{
								return row.low_sample;
							}
						).map(
							function (row)
							{
								return row.number;
							}
						);
						vm.ratio.data = [
							numbers.map(
								function ()
								{
									return 1;
								}
							),
							pluck(numbers,
								  "ratio")
						];
						vm.count.data = [pluck(numbers,
											   "expected"),
										 pluck(numbers,
											   "count")];
					}


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						vm.loading = true;
						LottoMaxApi.frequency({
							era: vm.filters.era ||
								 undefined,
							include_bonus: vm.filters.includeBonus ||
										   undefined,
							last: vm.filters.last ||
								  undefined
						}).then(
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
								vm.result = null;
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


					/*
					 * True when every number has too few draws (e.g. a small "last N").
					 */
					vm.allLowSample = function ()
					{
						return Boolean(vm.result) &&
							   vm.lowSample.length === vm.result.numbers.length;
					};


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
					 * The "Show expected line" checkbox: both charts, no new request.
					 * angular-chart watches datasetOverride and redraws the chart.
					 */
					vm.toggleExpected = function ()
					{
						vm.ratio.datasetOverride[0].hidden = !vm.showExpected;
						vm.count.datasetOverride[0].hidden = !vm.showExpected;
					};


					load();
				}
			]
		);
	}
)();
