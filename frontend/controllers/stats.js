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
		// The pairs table lists this many pairs, most often together first.
		var TOP_PAIRS = 20;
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
		// Heatmap colours as RGB: blue below 1.0, gold above (same as ACCENT, EXPECTED).
		var BELOW_RGB = [47,
						 93,
						 138];
		var ABOVE_RGB = [183,
						 121,
						 31];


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
		 * A shape chart: blue bars for the draws observed, a gold line for the draws
		 * chance predicts (series 0, first so Chart.js 2 draws it on top).
		 * rows: [{draws, expected}], labels: one per row, title(row) for the tooltip.
		 */
		function
		expectedChart(rows,
					  labels,
					  xLabel,
					  title)
		{
			return {
				data: [pluck(rows,
							 "expected"),
					   pluck(rows,
							 "draws")],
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
				labels: labels,
				options: {
					legend: {display: false},
					scales: {
						xAxes: [{scaleLabel: {display: true,
											  labelString: xLabel},
								 ticks: {autoSkip: false,
										 maxRotation: 0}}],
						yAxes: [{scaleLabel: {display: true,
											  labelString: "Draws"},
								 ticks: {beginAtZero: true}}]
					},
					tooltips: {
						callbacks: {
							label: function (item)
							{
								var row = rows[item.index];
								if (item.datasetIndex === 0)
								{
									return "Expected by chance: " + row.expected.toFixed(1);
								}

								return "Drawn: " + row.draws.toLocaleString("en-CA") + " draws";
							},
							title: function (items)
							{
								return title(rows[items[0].index]);
							}
						},
						// Last dataset first: the bar above the line.
						itemSort: function (a,
											b)
						{
							return b.datasetIndex - a.datasetIndex;
						},
						// One tooltip per bar, even with two datasets.
						mode: "index"
					}
				},
				series: ["Expected by chance",
						 "Draws"]
			};
		}


		/*
		 * The sum buckets worth showing: the API covers every possible sum (20-29 to
		 * 340-349), but the extremes almost never happen. Keep the buckets from the
		 * first to the last that was drawn or that chance expects at least once.
		 */
		function
		sumBuckets(buckets)
		{
			var shown = buckets.map(
				function (bucket)
				{
					return 0 < bucket.draws ||
						   1 <= bucket.expected;
				}
			);
			var first = shown.indexOf(true);
			var last = shown.lastIndexOf(true);

			return buckets.slice(first,
								 last + 1);
		}


		/*
		 * "1–24 in the 1–49 era, 1–25 in the 1–50 era" from {"49": 24, "50": 25}.
		 */
		function
		lowText(lowUpTo)
		{
			return Object.keys(lowUpTo).map(
				function (era)
				{
					return "1–" + lowUpTo[era] + " in the 1–" + era + " era";
				}
			).join(", ");
		}


		/*
		 * Heatmap colour for a ratio: white at 1.0, full blue at 0.5 or less, full gold
		 * at 2.0 or more. Uses log2, so 0.5 and 2.0 are equally far from 1.0.
		 */
		function
		ratioColour(ratio)
		{
			var strength = Math.max(-1,
									Math.min(1,
											 Math.log2(ratio)));
			var base = (strength < 0) ?
					   BELOW_RGB :
					   ABOVE_RGB;
			var amount = Math.abs(strength);

			return "rgb(" + base.map(
				function (value)
				{
					return Math.round(255 + (value - 255) * amount);
				}
			).join(",") + ")";
		}


		/*
		 * The heatmap: one row per number, one square per other number. A pair shows
		 * twice (7 & 18 in row 7 and in row 18), so any number can be read across.
		 * pairs: the API rows (any order). Returns {byKey, numbers, rows}, where a
		 * square's key is "first-second" (null on the diagonal).
		 */
		function
		heatmap(pairs)
		{
			var byKey = {};
			var highest = 0;
			var numbers = [];
			var number;
			pairs.forEach(
				function (pair)
				{
					byKey[pair.first + "-" + pair.second] = pair;
					highest = Math.max(highest,
									   pair.second);
				}
			);
			for (number = 1; number <= highest; number++)
			{
				numbers.push(number);
			}

			return {
				byKey: byKey,
				numbers: numbers,
				rows: numbers.map(
					function (row)
					{
						return {
							cells: numbers.map(
								function (column)
								{
									var key = Math.min(row,
													   column) + "-" + Math.max(row,
																				column);
									if (row === column)
									{
										return {colour: "",
												key: null};
									}

									return {colour: ratioColour(byKey[key].ratio),
											key: key};
								}
							),
							number: row
						};
					}
				)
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


		/*
		 * Live numbers for the gaps "How is this calculated?" panel. The newest draw's
		 * range N comes back from the API's average gap, (N − picks) / picks.
		 */
		function
		gapsExplanation(data)
		{
			var picks = data.include_bonus ?
						8 :
						7;
			var expectedGap = data.numbers[0].expected_gap;
			var highest = Math.round(picks * (1 + expectedGap));
			var missChance = (highest - picks) / highest;

			return {expectedGap: expectedGap,
					highest: highest,
					missed: highest - picks,
					picks: picks,
					threeInRow: Math.pow(missChance,
										 3),
					twoInRow: Math.pow(missChance,
									   2)};
		}


		/*
		 * Live numbers for the shape "How is this calculated?" panel:
		 * - the eras in these draws, each with its count of odd numbers, (N + 1) / 2
		 * - the share of draws chance gives 3 or 4 odd numbers
		 * - the normal range of the average sum: the expected average ± 2 standard
		 *   deviations of an average over the draws. One draw's sum has a standard
		 *   deviation of √(7 × (N² − 1) / 12 × (N − 7) / (N − 1)) (drawing without
		 *   putting numbers back), using the largest range in these draws.
		 */
		function
		shapeExplanation(data)
		{
			var eras = Object.keys(data.low_up_to).map(Number);
			var highest = Math.max.apply(null,
										 eras);
			var sdOne = Math.sqrt(7 * (highest * highest - 1) / 12 * (highest - 7) / (highest - 1));
			var sdAverage = sdOne / Math.sqrt(data.draws);

			return {eras: eras.map(
						function (era)
						{
							return {era: era,
									odd: (era + 1 - (era + 1) % 2) / 2};
						}
					),
					oddMiddle: (data.odd[3].expected + data.odd[4].expected) / data.draws,
					sdAverage: sdAverage,
					sdOne: sdOne,
					sumHigh: data.sum.expected_average + 2 * sdAverage,
					sumLow: data.sum.expected_average - 2 * sdAverage};
		}


		/*
		 * Chance that a count with `draws` tries and chance p each goes past limit:
		 * the binomial distribution, added up term by term. pmf(k + 1) comes from pmf(k),
		 * so no big factorials are needed.
		 */
		function
		chanceAbove(draws,
					chance,
					limit)
		{
			var pmf = Math.pow(1 - chance,
							   draws);
			var total = 0;
			for (var k = 0; k <= draws; k++)
			{
				if (limit < k)
				{
					total += pmf;
				}

				pmf = pmf * (draws - k) / (k + 1) * chance / (1 - chance);
			}

			return total;
		}


		/*
		 * Live numbers for the pairs "How is this calculated?" panel:
		 * - top: the pair drawn together most often (the API sends it first)
		 * - high: the limit that pair's count stays below nearly always by chance alone,
		 *   its expected count + 2 × √(opportunities × p × (1 − p)), p = expected /
		 *   opportunities
		 * - above: how many pairs went past their own such limit, and expectedAbove: how
		 *   many chance alone puts past it (exact binomial chances, added over the pairs;
		 *   pair counts are small whole numbers, so this is more than a bell curve's 2.3%)
		 */
		function
		pairsExplanation(data)
		{
			var above = 0;
			var expectedAbove = 0;
			data.pairs.forEach(
				function (pair)
				{
					var chance = pair.expected / pair.opportunities;
					var limit = pair.expected + 2 * Math.sqrt(pair.opportunities * chance * (1 - chance));
					if (limit < pair.count)
					{
						above += 1;
					}

					expectedAbove += chanceAbove(pair.opportunities,
												 chance,
												 limit);
				}
			);
			var top = data.pairs[0];
			var topChance = top.expected / top.opportunities;

			return {above: above,
					expectedAbove: Math.round(expectedAbove),
					high: top.expected + 2 * Math.sqrt(top.opportunities * topChance * (1 - topChance)),
					top: top};
		}


		angular.module(
			"lottoMax"
		).controller(
			"StatsController",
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
					vm.eras = ERAS;
					vm.error = null;
					vm.filters = {era: "",
								  includeBonus: false,
								  last: null};
					vm.gaps = null;
					vm.hovered = null;
					vm.loading = false;
					vm.pairs = null;
					// The view switch in Pairs: "heatmap" or "table" (most often together).
					vm.pairsView = "heatmap";
					vm.probabilityUrl = PROBABILITY_URL;
					vm.result = null;
					vm.shape = null;
					// The chart switch in Shape of draws: "sum", "odd" or "low".
					vm.shapeChart = "sum";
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
						if (vm.section === "pairs")
						{
							vm.hovered = null;
							vm.pairs = heatmap(data.pairs);
							// The API sends the pairs most often together first.
							vm.pairs.top = data.pairs.slice(0,
															TOP_PAIRS);
							vm.pairs.explain = data.pairs.length ?
											   pairsExplanation(data) :
											   null;
						}

						if (vm.section === "shape")
						{
							vm.shape = {
								consecutive: data.consecutive,
								explain: data.draws ?
										 shapeExplanation(data) :
										 null,
								low: expectedChart(
									data.low,
									pluck(data.low,
										  "count"),
									"Low numbers in the draw",
									function (row)
									{
										return row.count + " low, " + (7 - row.count) + " high";
									}
								),
								lowText: lowText(data.low_up_to),
								odd: expectedChart(
									data.odd,
									pluck(data.odd,
										  "count"),
									"Odd numbers in the draw",
									function (row)
									{
										return row.count + " odd, " + (7 - row.count) + " even";
									}
								),
								sum: expectedChart(
									sumBuckets(data.sum.buckets),
									// Only where each range starts, so the labels fit.
									pluck(sumBuckets(data.sum.buckets),
										  "from"),
									"Sum of the 7 numbers (from)",
									function (row)
									{
										return "Sum " + row.from + "–" + row.to;
									}
								)
							};
						}

						if (vm.section === "gaps")
						{
							vm.gaps = {chart: gapsChart(data.numbers),
									   explain: data.numbers.length ?
												gapsExplanation(data) :
												null,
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


					/*
					 * Mouse over the heatmap (one handler for the whole grid): show the
					 * pair under the pointer, read from the square's data-key.
					 */
					vm.hover = function (event)
					{
						var key = event.target.getAttribute("data-key");
						vm.hovered = (key && vm.pairs.byKey[key]) ||
									 null;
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
