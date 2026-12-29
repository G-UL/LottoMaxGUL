/*
 * LottoMaxApi: the only place that talks to the REST API (see docs/API.md).
 * Every method returns a promise that resolves with the response body, or
 * rejects with a message that can be shown to the user.
 */
(
	function ()
	{
		"use strict";
		angular.module(
			"lottoMax"
		).factory(
			"LottoMaxApi",
			[
				"$http",
				"$q",
				"API_URL",
				function ($http,
						  $q,
						  API_URL)
				{
					/*
					 * Turn a failed response into a message:
					 * 404 {"detail": "..."}, 400 {"era": "Must be one of 49, 50, 52."}.
					 */
					function
					errorMessage(error)
					{
						var data = error.data;
						if (error.status <= 0)
						{
							return "Could not reach the server.";
						}

						if (data &&
							data.detail)
						{
							return data.detail;
						}

						if (data &&
							typeof data === "object")
						{
							return Object.keys(data).map(
								function (name)
								{
									return name + ": " + data[name];
								}
							).join(" ");
						}

						return "Something went wrong (HTTP " + error.status + ").";
					}


					/*
					 * Resolve with the response body, or reject with a message.
					 */
					function
					unwrap(request)
					{
						return request.then(
							function
							successCallback(response)
							{
								return response.data;
							},
							function
							errorCallback(error)
							{
								return $q.reject(errorMessage(error));
							}
						);
					}


					/*
					 * GET API_URL + path with optional query parameters.
					 */
					function
					get(path,
						params)
					{
						return unwrap($http.get(API_URL + path,
												{params: params}));
					}


					/*
					 * POST body as JSON to API_URL + path.
					 */
					function
					post(path,
						 body)
					{
						return unwrap($http.post(API_URL + path,
												 body));
					}


					return {
						/*
						 * Compare one line of 7 numbers with every past draw:
						 * {numbers, draws, summary: [{matches, draws, with_bonus,
						 * expected}], results: [draw + matched, bonus_matched]}.
						 */
						check: function (numbers)
						{
							return post("check/",
										{numbers: numbers});
						},
						/*
						 * Numbers drawn with all the picked ones: {numbers, era,
						 * include_bonus, draws, sample, small_sample_below, companions:
						 * [{number, count, draws, rate, expected, expected_rate, ratio}]}.
						 * params: numbers ("7,18"), era, include_bonus.
						 */
						companions: function (params)
						{
							return get("stats/companions/",
									   params);
						},
						/*
						 * One page of draws, newest first: {count, next, previous, results}.
						 * params: era, from, to (YYYY-MM-DD), page.
						 */
						draws: function (params)
						{
							return get("draws/",
									   params);
						},
						/*
						 * Per-number statistics: {era, last, include_bonus, draws,
						 * low_sample_below, numbers: [{number, count, opportunities,
						 * frequency, expected, ratio, low_sample}]}.
						 * params: era, last, include_bonus.
						 */
						frequency: function (params)
						{
							return get("stats/frequency/",
									   params);
						},
						/*
						 * Draws since each number last appeared: {era, include_bonus, draws,
						 * newest, numbers: [{number, draws_since, last_seen, possible,
						 * longest, chance, expected_gap}]}.
						 * params: era, include_bonus.
						 */
						gaps: function (params)
						{
							return get("stats/gaps/",
									   params);
						},
						latestDraw: function ()
						{
							return get("draws/latest/");
						},
						/*
						 * Odds of matching 0–7 numbers with one line:
						 * {pool, picks, combinations, odds: [{matches, ways,
						 * probability, one_in}]}, from 7 matches down to 0.
						 * pool: 49, 50 or 52.
						 */
						odds: function (pool)
						{
							return get("stats/odds/",
									   {pool: pool});
						},
						/*
						 * How often each pair was drawn together, most often first:
						 * {era, last, top, draws, pairs: [{first, second, count,
						 * opportunities, expected, ratio}]}.
						 * params: era, last, top (all pairs without it).
						 */
						pairs: function (params)
						{
							return get("stats/pairs/",
									   params);
						},
						/*
						 * Sum, odd/even, low/high and numbers in a row next to chance:
						 * {era, last, draws, low_up_to, sum: {average, expected_average,
						 * buckets}, odd, low, consecutive}.
						 * params: era, last.
						 */
						summary: function (params)
						{
							return get("stats/summary/",
									   params);
						}
					};
				}
			]
		);
	}
)();
