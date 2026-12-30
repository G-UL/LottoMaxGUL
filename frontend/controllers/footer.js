/*
 * Footer: how far the data goes, e.g. "Data up to Fri, Dec 18, 2026 (1,297 draws).",
 * so a stalled scheduled update shows on the site. One request (the first page of
 * draws has the newest draw and the total count) when the page loads.
 */
(
	function ()
	{
		"use strict";
		angular.module(
			"lottoMax"
		).controller(
			"FooterController",
			[
				"$filter",
				"LottoMaxApi",
				function ($filter,
						  LottoMaxApi)
				{
					var vm = this;
					// Stays "" (the line is hidden) until the answer comes, or on an error.
					vm.dataText = "";


					LottoMaxApi.draws(
						{}
					).then(
						function
						successCallback(data)
						{
							if (!data.results.length)
							{
								return ;
							}

							vm.dataText = "Data up to " +
										  $filter("date")(data.results[0].date,
														  "EEE, MMM d, y") +
										  " (" + $filter("number")(data.count) + " draws).";
						}
					);
				}
			]
		);
	}
)();
