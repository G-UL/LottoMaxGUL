/*
 * Frequency page: how often each number was drawn (GET stats/frequency/).
 * Two charts:
 * - ratio: count / expected, fair across the 1–49, 1–50 and 1–52 eras
 * - count: times drawn, with the expected count as a line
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
					// Last dataset first: "Drawn" above "Expected" in the count chart.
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


		angular.module(
			"lottoMax"
		).controller(
			"FrequencyController",
			[
				"LottoMaxApi",
				function (LottoMaxApi)
				{
					var vm = this;
					vm.error = null;
					vm.labels = [];
					vm.loading = true;
					vm.lowSample = [];
					vm.result = null;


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
						datasetOverride: {backgroundColor: ACCENT,
										  hoverBackgroundColor: ACCENT_HOVER},
						options: chartOptions(
							"Ratio (1.0 = as chance predicts)",
							function (item)
							{
								var row = rowFor(item);
								var text = "Ratio " + row.ratio +
										   " (drawn " + row.count +
										   " times, expected " + row.expected.toFixed(1) + ")";
								if (row.low_sample)
								{
									text += ", too few draws to judge";
								}

								return text;
							}
						)
					};
					vm.count = {
						data: [],
						// Series 0: line (expected). Series 1: bars (times drawn).
						// Chart.js 2 draws the first dataset on top, so the line comes first.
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


					LottoMaxApi.frequency().then(
						function
						successCallback(data)
						{
							var numbers = data.numbers;
							vm.result = data;
							vm.labels = numbers.map(
								function (row)
								{
									return row.number;
								}
							);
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
							vm.ratio.data = numbers.map(
								function (row)
								{
									return row.ratio;
								}
							);
							vm.count.data = [numbers.map(
												 function (row)
												 {
													 return row.expected;
												 }
											 ),
											 numbers.map(
												 function (row)
												 {
													 return row.count;
												 }
											 )];
						},
						function
						errorCallback(message)
						{
							vm.error = message;
						}
					).finally(
						function ()
						{
							vm.loading = false;
						}
					);
				}
			]
		);
	}
)();
