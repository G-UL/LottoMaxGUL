/*
 * Odds page: the chance of matching 0–7 numbers with one line, for each number
 * range (GET stats/odds/?pool=), and how the last change (1–50 to 1–52) moved it.
 */
(
	function ()
	{
		"use strict";
		// Oldest first, as Lotto Max grew: 1–49, 1–50, 1–52.
		var POOLS = [49,
					 50,
					 52];


		/*
		 * A probability as a short percentage: "42.72%", "0.43%", "< 0.01%".
		 */
		function
		percent(probability)
		{
			var value = probability * 100;
			if (value < 0.01)
			{
				return "< 0.01%";
			}

			return value.toFixed(2) + "%";
		}


		/*
		 * "1 in 2.3" for small numbers, "1 in 133,784,560" for large ones.
		 */
		function
		oneIn(value)
		{
			if (value < 10)
			{
				return "1 in " + value.toFixed(1);
			}

			return "1 in " + Math.round(value).toLocaleString("en-CA");
		}


		/*
		 * How 1–52 compares with 1–50 for one row: "1.34× harder", "1.05× easier",
		 * or "About the same" when the ratio rounds to 1.00.
		 */
		function
		change(before,
			   after)
		{
			var ratio = after.one_in / before.one_in;
			if (0.995 <= ratio &&
				ratio < 1.005)
			{
				return "About the same";
			}

			if (ratio < 1)
			{
				return (1 / ratio).toFixed(2) + "× easier";
			}

			return ratio.toFixed(2) + "× harder";
		}


		angular.module(
			"lottoMax"
		).controller(
			"OddsController",
			[
				"$q",
				"LottoMaxApi",
				function ($q,
						  LottoMaxApi)
				{
					var vm = this;
					vm.error = null;
					vm.loading = true;
					vm.pools = [];
					vm.rows = [];


					/*
					 * One table row per number of matches, one cell per pool.
					 * results: the API responses, in POOLS order.
					 */
					function
					buildRows(results)
					{
						var old = results[POOLS.indexOf(50)];
						var current = results[POOLS.indexOf(52)];

						return results[0].odds.map(
							function (first,
									  i)
							{
								return {cells: results.map(
											function (result)
											{
												var row = result.odds[i];

												return {oneIn: oneIn(row.one_in),
														percent: percent(row.probability)};
											}
										),
										change: change(old.odds[i],
													   current.odds[i]),
										matches: first.matches};
							}
						);
					}


					$q.all(
						POOLS.map(
							function (pool)
							{
								return LottoMaxApi.odds(pool);
							}
						)
					).then(
						function
						successCallback(results)
						{
							vm.pools = results.map(
								function (result)
								{
									return {combinations: result.combinations,
											pool: result.pool};
								}
							);
							vm.rows = buildRows(results);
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
