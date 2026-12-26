/*
 * Home page: the latest draw (GET draws/latest/) and the next scheduled draw date.
 */
(
	function ()
	{
		"use strict";
		// Lotto Max draws on Tuesdays and Fridays (Date.getDay(): 0 = Sunday).
		var DRAW_DAYS = [2,
						 5];


		/*
		 * Return the first Tuesday or Friday on or after `from`.
		 * Holiday schedule changes are not known here.
		 */
		function
		nextDrawDate(from)
		{
			var day = new Date(from.getFullYear(),
							   from.getMonth(),
							   from.getDate());
			while (DRAW_DAYS.indexOf(day.getDay()) < 0)
			{
				day.setDate(day.getDate() + 1);
			}

			return day;
		}


		angular.module(
			"lottoMax"
		).controller(
			"HomeController",
			[
				"$http",
				"API_URL",
				function ($http,
				          API_URL)
				{
					var vm = this;
					vm.error = null;
					vm.latest = null;
					vm.loading = true;
					vm.nextDraw = nextDrawDate(new Date());
					$http.get(
						API_URL + "draws/latest/"
					).then(
						function
						successCallback(response)
						{
							vm.latest = response.data;
						},
						function
						errorCallback(error)
						{
							vm.error = (error.data &&
										error.data.detail) ||
							           "Could not load the latest draw.";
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
