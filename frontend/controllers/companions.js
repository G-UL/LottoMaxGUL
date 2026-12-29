/*
 * Companions page: pick 1 to 6 numbers and see how often every other number was drawn
 * in the draws that had all of them (GET stats/companions/). The page loads as soon as
 * the picks or the filters change. A warning banner above the results always shows
 * how many draws the result is based on (see docs/SPEC.md, "Emphasized warning").
 */
(
	function ()
	{
		"use strict";
		var HIGHEST = 52;
		// Must match MAX_COMPANION_PICKS in apps/draws/stats.py.
		var MAX_PICKS = 6;
		// Colours: --accent and --bonus in css/app.css.
		var ACCENT = "#2F5D8A";
		var ACCENT_HOVER = "#24486B";
		var EXPECTED = "#B7791F";


		/*
		 * [1, 2, ..., HIGHEST]: the buttons of the number picker.
		 */
		function
		allNumbers()
		{
			var numbers = [];
			for (var number = 1; number <= HIGHEST; number++)
			{
				numbers.push(number);
			}

			return numbers;
		}


		/*
		 * A rate (0.204) as a percentage for the chart (20.4), or null for no bar.
		 */
		function
		percent(rate)
		{
			if (rate === null)
			{
				return null;
			}

			return Math.round(rate * 1000) / 10;
		}


		/*
		 * The chart for one API response: a bar per number from 1 to the highest in play
		 * (none for the picked numbers), and the gold line chance predicts. Series 0 is
		 * the line, first so Chart.js 2 draws it on top.
		 */
		function
		companionsChart(data)
		{
			var byNumber = {};
			var highest = 0;
			var labels = [];
			var number;
			data.companions.forEach(
				function (row)
				{
					byNumber[row.number] = row;
					highest = Math.max(highest,
									   row.number);
				}
			);
			for (number = 1; number <= highest; number++)
			{
				labels.push(number);
			}

			/*
			 * One value per label; null where the number is picked.
			 */
			function
			values(key)
			{
				return labels.map(
					function (label)
					{
						return byNumber[label] ?
							   percent(byNumber[label][key]) :
							   null;
					}
				);
			}


			return {
				// Chance for the lowest companion number (51 and 52 differ a little
				// across eras, so the page says "about").
				chance: percent(data.companions[0].expected_rate),
				data: [values("expected_rate"),
					   values("rate")],
				datasetOverride: [{backgroundColor: EXPECTED,
								   borderColor: EXPECTED,
								   borderWidth: 2,
								   fill: false,
								   pointRadius: 0,
								   spanGaps: true,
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
						// autoSkip: false shows all numbers.
						xAxes: [{scaleLabel: {display: true,
											  labelString: "Number"},
								 ticks: {autoSkip: false,
										 fontSize: 10,
										 maxRotation: 0}}],
						yAxes: [{scaleLabel: {display: true,
											  labelString: "% of those draws"},
								 ticks: {beginAtZero: true}}]
					},
					tooltips: {
						callbacks: {
							label: function (item)
							{
								var row = byNumber[labels[item.index]];
								if (!row)
								{
									return "One of your numbers";
								}

								if (item.datasetIndex === 0)
								{
									return "Chance predicts " + row.expected.toFixed(1) +
										   " (" + percent(row.expected_rate) + "%)";
								}

								return "Drawn with yours in " + row.count + " of " + row.draws +
									   " draws (" + percent(row.rate) + "%)";
							},
							title: function (items)
							{
								return "Number " + items[0].xLabel;
							}
						},
						// Only one line for a picked number (no bar, no expected value).
						filter: function (item)
						{
							return Boolean(byNumber[labels[item.index]]) ||
								   item.datasetIndex === 1;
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
				series: ["Chance predicts",
						 "Drawn with yours"]
			};
		}


		/*
		 * Live numbers for the "How is this calculated?" panel:
		 * - example: the number drawn most often with the picked ones
		 * - k, picks, highest: for the formula (picks - k) / (highest - k)
		 * - low, high: where a bar usually lands by chance alone, the chance plus or
		 *   minus two standard deviations of a rate over the sample:
		 *   p ± 2 × √(p × (1 − p) ÷ n)
		 */
		function
		explanation(data)
		{
			var example = data.companions.reduce(
				function (best,
						  row)
				{
					return (best.count < row.count) ?
						   row :
						   best;
				}
			);
			var chance = example.expected_rate;
			var spread = 2 * Math.sqrt(chance * (1 - chance) / example.draws);

			return {example: example,
					high: percent(Math.min(1,
										   chance + spread)),
					highest: data.era ||
							 HIGHEST,
					k: data.numbers.length,
					low: percent(Math.max(0,
										  chance - spread)),
					picks: data.include_bonus ?
						   8 :
						   7};
		}


		angular.module(
			"lottoMax"
		).controller(
			"CompanionsController",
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
					vm.chart = null;
					vm.error = null;
					vm.explain = null;
					vm.filters = {era: "",
								  includeBonus: false};
					vm.loading = false;
					vm.maxPicks = MAX_PICKS;
					vm.numbers = allNumbers();
					vm.picked = [];
					vm.probabilityUrl = PROBABILITY_URL;
					vm.result = null;


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						if (!vm.picked.length)
						{
							// Nothing to ask; also drops any answer still on its way.
							vm.loading = false;
							vm.result = null;

							return ;
						}

						vm.loading = true;
						LottoMaxApi.companions({
							era: vm.filters.era ||
								 undefined,
							include_bonus: vm.filters.includeBonus ||
										   undefined,
							numbers: vm.picked.join(",")
						}).then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.result = data;
								vm.chart = companionsChart(data);
								vm.explain = data.sample ?
											 explanation(data) :
											 null;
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


					function
					sortPicked()
					{
						vm.picked.sort(
							function (a,
									  b)
							{
								return a - b;
							}
						);
					}


					/*
					 * A number can be picked when it was in play in the chosen era
					 * (51 and 52 only from 2026-04-14).
					 */
					vm.isAvailable = function (number)
					{
						return !vm.filters.era ||
							   number <= Number(vm.filters.era);
					};


					vm.isFull = function ()
					{
						return vm.picked.length === MAX_PICKS;
					};


					vm.isPicked = function (number)
					{
						return vm.picked.indexOf(number) !== -1;
					};


					/*
					 * The era or bonus filter changed: drop picks the era does not
					 * have, then load again.
					 */
					vm.apply = function ()
					{
						vm.picked = vm.picked.filter(vm.isAvailable);
						load();
					};


					vm.clear = function ()
					{
						vm.picked = [];
						load();
					};


					/*
					 * Pick or unpick a number, then load. Full picks ignore new ones.
					 */
					vm.toggle = function (number)
					{
						var index = vm.picked.indexOf(number);
						if (index !== -1)
						{
							vm.picked.splice(index,
											 1);
						}
						else if (vm.picked.length < MAX_PICKS)
						{
							vm.picked.push(number);
							sortPicked();
						}
						else
						{
							return ;
						}

						load();
					};


					/*
					 * "7", "7 and 18", "7, 18 and 30": the picked numbers of the result.
					 */
					vm.pickedList = function ()
					{
						var numbers = vm.result.numbers;
						var last = numbers[numbers.length - 1];
						if (numbers.length === 1)
						{
							return String(last);
						}

						return numbers.slice(0,
											 -1).join(", ") + " and " + last;
					};


					/*
					 * "7 was", "7 and 18 were both", "7, 18 and 30 were all": the start
					 * of the sentence about the sample.
					 */
					vm.pickedText = function ()
					{
						var count = vm.result.numbers.length;
						if (count === 1)
						{
							return vm.pickedList() + " was";
						}

						return vm.pickedList() +
							   (count === 2 ?
								" were both" :
								" were all");
					};


					/*
					 * True when the sample is too small to mean anything
					 * (fewer than small_sample_below draws).
					 */
					vm.isSmallSample = function ()
					{
						return Boolean(vm.result) &&
							   vm.result.sample < vm.result.small_sample_below;
					};
				}
			]
		);
	}
)();
