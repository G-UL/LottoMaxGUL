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
		// The panel works through this many matches as its example (the smallest prize).
		var EXAMPLE_MATCHES = 3;
		var LINE_SIZE = 7;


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


		/*
		 * C(n, k): the number of ways to choose k items from n, ignoring order.
		 * Exact for the small values the panel needs.
		 */
		function
		comb(n,
			 k)
		{
			var result = 1;
			for (var i = 1; i <= k; i++)
			{
				result = result * (n - k + i) / i;
			}

			return Math.round(result);
		}


		/*
		 * Live numbers for the "How is this calculated?" panel: EXAMPLE_MATCHES of 7 in
		 * the newest range, worked through from the API's answer for that pool.
		 */
		function
		explanation(result)
		{
			var row = result.odds.filter(
				function (odds)
				{
					return odds.matches === EXAMPLE_MATCHES;
				}
			)[0];

			return {combinations: result.combinations,
					fromYours: comb(LINE_SIZE,
									EXAMPLE_MATCHES),
					fromRest: comb(result.pool - LINE_SIZE,
								   LINE_SIZE - EXAMPLE_MATCHES),
					matches: EXAMPLE_MATCHES,
					oneIn: oneIn(row.one_in),
					percent: percent(row.probability),
					pool: result.pool,
					rest: LINE_SIZE - EXAMPLE_MATCHES,
					unpicked: result.pool - LINE_SIZE,
					ways: row.ways};
		}


		angular.module(
			"lottoMax"
		).controller(
			"OddsController",
			[
				"$q",
				"LottoMaxApi",
				"PROBABILITY_URL",
				function ($q,
						  LottoMaxApi,
						  PROBABILITY_URL)
				{
					var vm = this;
					vm.error = null;
					vm.explain = null;
					vm.loading = true;
					vm.pools = [];
					vm.probabilityUrl = PROBABILITY_URL;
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
							vm.explain = explanation(results[POOLS.indexOf(52)]);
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
