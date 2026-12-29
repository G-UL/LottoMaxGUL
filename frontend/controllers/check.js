/*
 * Check page: pick one line of 7 numbers and see how it did in every past draw
 * (POST check/). Nothing is stored.
 */
(
	function ()
	{
		"use strict";
		var HIGHEST = 52;
		var LINE_SIZE = 7;
		// The panel works through this many matches as its example (the smallest prize).
		var EXAMPLE_MATCHES = 3;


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
		 * Live numbers for the "How is this calculated?" panel: the EXAMPLE_MATCHES row
		 * of the summary, its average chance per draw (expected / draws), and where its
		 * count usually lands by chance alone: expected ± 2 × √(draws × p × (1 − p)).
		 */
		function
		explanation(data)
		{
			var row = data.summary.filter(
				function (summary)
				{
					return summary.matches === EXAMPLE_MATCHES;
				}
			)[0];
			var chance = row.expected / data.draws;
			var spread = 2 * Math.sqrt(data.draws * chance * (1 - chance));

			return {chance: chance,
					high: Math.round(row.expected + spread),
					low: Math.max(0,
								  Math.round(row.expected - spread)),
					row: row};
		}


		angular.module(
			"lottoMax"
		).controller(
			"CheckController",
			[
				"LottoMaxApi",
				"PROBABILITY_URL",
				function (LottoMaxApi,
						  PROBABILITY_URL)
				{
					var vm = this;
					// Only the newest request may update the page (fast clicks).
					var requestId = 0;
					vm.error = null;
					vm.explain = null;
					vm.lineSize = LINE_SIZE;
					vm.loading = false;
					vm.numbers = allNumbers();
					vm.picked = [];
					vm.probabilityUrl = PROBABILITY_URL;
					vm.result = null;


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


					vm.isPicked = function (number)
					{
						return vm.picked.indexOf(number) !== -1;
					};


					/*
					 * Pick or unpick a number. A full line ignores new picks.
					 */
					vm.toggle = function (number)
					{
						var index = vm.picked.indexOf(number);
						if (index !== -1)
						{
							vm.picked.splice(index,
											 1);
						}
						else if (vm.picked.length < LINE_SIZE)
						{
							vm.picked.push(number);
							sortPicked();
						}
					};


					vm.isFull = function ()
					{
						return vm.picked.length === LINE_SIZE;
					};


					/*
					 * 7 different random numbers from 1 to 52.
					 */
					vm.quickPick = function ()
					{
						var pool = allNumbers();
						vm.picked = [];
						while (vm.picked.length < LINE_SIZE)
						{
							vm.picked.push(pool.splice(Math.floor(Math.random() * pool.length),
													   1)[0]);
						}

						sortPicked();
					};


					vm.clear = function ()
					{
						vm.picked = [];
					};


					vm.check = function ()
					{
						var id;
						if (!vm.isFull())
						{
							return ;
						}

						id = ++requestId;
						vm.error = null;
						vm.loading = true;
						LottoMaxApi.check(
							vm.picked.slice()
						).then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.result = data;
								vm.explain = data.draws ?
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
					};


					/*
					 * An expected count for the summary table: "56.97", or "< 0.01" for
					 * tiny values. The API rounds to 4 decimals, so 7 of 7 arrives as 0.0
					 * although it is never really 0 when there are draws.
					 */
					vm.expected = function (value)
					{
						if (vm.result.draws === 0)
						{
							return "0";
						}

						if (value < 0.01)
						{
							return "< 0.01";
						}

						return value.toFixed(2);
					};


					/*
					 * True when number of a result's draw is on the checked line.
					 */
					vm.isMatched = function (result,
											 number)
					{
						return result.matched.indexOf(number) !== -1;
					};
				}
			]
		);
	}
)();
