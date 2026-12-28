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
						}
					};
				}
			]
		);
	}
)();
