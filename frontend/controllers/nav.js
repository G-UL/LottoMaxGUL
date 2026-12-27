/*
 * Header navigation: marks the link of the page that is shown.
 */
(
	function ()
	{
		"use strict";
		angular.module(
			"lottoMax"
		).controller(
			"NavController",
			[
				"$location",
				function ($location)
				{
					var vm = this;


					/*
					 * True when path ("/", "/draws", ...) is the current route.
					 */
					vm.isActive = function (path)
					{
						return $location.path() === path;
					};
				}
			]
		);
	}
)();
