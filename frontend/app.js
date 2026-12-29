/*
 * LottoMaxGUL: the AngularJS app (module, routes).
 * Data comes from the Django REST API under /api/lotto-max/ (see docs/API.md).
 */
(
	function ()
	{
		"use strict";
		// Must match STATIC_URL in config/settings.py.
		var STATIC_URL = "/static/";
		angular.module(
			"lottoMax",
			["ngRoute",
			 "chart.js"]
		).constant(
			"API_URL",
			"/api/lotto-max/"
		).constant(
			// Era filter options (see apps/draws/eras.py); "" means all eras.
			"ERAS",
			[{label: "All eras",
			  value: ""},
			 {label: "1–52 (2026-04-14 onward)",
			  value: "52"},
			 {label: "1–50 (2019-05-14 to 2026-04-13)",
			  value: "50"},
			 {label: "1–49 (2009-09-25 to 2019-05-13)",
			  value: "49"}]
		).constant(
			// docs/PROBABILITY.md on GitHub: "Learn more" links add a #section.
			"PROBABILITY_URL",
			"https://github.com/G-UL/LottoMaxGUL/blob/main/docs/PROBABILITY.md"
		).config([
			"$routeProvider",
			function ($routeProvider)
			{
				$routeProvider.when(
					"/",
					{controller: "HomeController",
					 controllerAs: "home",
					 templateUrl: STATIC_URL + "views/home.html"}
				).when(
					"/check",
					{controller: "CheckController",
					 controllerAs: "check",
					 templateUrl: STATIC_URL + "views/check.html"}
				).when(
					"/companions",
					{controller: "CompanionsController",
					 controllerAs: "companions",
					 templateUrl: STATIC_URL + "views/companions.html"}
				).when(
					"/draws",
					{controller: "DrawsController",
					 controllerAs: "draws",
					 templateUrl: STATIC_URL + "views/draws.html"}
				).when(
					"/frequency",
					{controller: "FrequencyController",
					 controllerAs: "frequency",
					 templateUrl: STATIC_URL + "views/frequency.html"}
				).when(
					"/odds",
					{controller: "OddsController",
					 controllerAs: "odds",
					 templateUrl: STATIC_URL + "views/odds.html"}
				).when(
					"/stats",
					{controller: "StatsController",
					 controllerAs: "stats",
					 templateUrl: STATIC_URL + "views/stats.html"}
				).otherwise(
					{redirectTo: "/"}
				);
			}
		]);
	}
)();
