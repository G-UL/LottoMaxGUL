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
					"/draws",
					{controller: "DrawsController",
					 controllerAs: "draws",
					 templateUrl: STATIC_URL + "views/draws.html"}
				).when(
					"/frequency",
					{controller: "FrequencyController",
					 controllerAs: "frequency",
					 templateUrl: STATIC_URL + "views/frequency.html"}
				).otherwise(
					{redirectTo: "/"}
				);
			}
		]);
	}
)();
