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
				"LottoMaxApi",
				function (LottoMaxApi)
				{
					var vm = this;
					vm.error = null;
					vm.latest = null;
					vm.loading = true;
					vm.nextDraw = nextDrawDate(new Date());
					LottoMaxApi.latestDraw().then(
						function
						successCallback(draw)
						{
							vm.latest = draw;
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
