/*
 * Stats page: three sections behind one switch, each from its own API endpoint.
 * - gaps: draws since each number last appeared (GET stats/gaps/)
 * - shape: sum, odd/even, low/high and numbers in a row (GET stats/summary/)
 * - pairs: how often each pair was drawn together (GET stats/pairs/)
 * Only the chosen section is loaded. Filters: era for all three, last N draws for
 * shape and pairs, include the bonus number for gaps.
 */
(
	function ()
	{
		"use strict";
		// What each section can be filtered by (matches the API parameters).
		var USES_BONUS = {gaps: true,
						  pairs: false,
						  shape: false};
		var USES_LAST = {gaps: false,
						 pairs: true,
						 shape: true};


		angular.module(
			"lottoMax"
		).controller(
			"StatsController",
			[
				"ERAS",
				"LottoMaxApi",
				function (ERAS,
						  LottoMaxApi)
				{
					var vm = this;
					// Only the newest request may update the page (fast clicks).
					var requestId = 0;
					vm.eras = ERAS;
					vm.error = null;
					vm.filters = {era: "",
								  includeBonus: false,
								  last: null};
					vm.loading = false;
					vm.result = null;
					// The section switch: "gaps", "shape" or "pairs". The view swaps
					// sections with ng-if (Chart.js 2 cannot size a hidden chart).
					vm.section = "gaps";
					vm.summary = "";


					/*
					 * The API call for the chosen section, with only the filters it takes.
					 */
					function
					request()
					{
						var params = {era: vm.filters.era ||
										   undefined};
						if (USES_BONUS[vm.section])
						{
							params.include_bonus = vm.filters.includeBonus ||
												   undefined;
						}

						if (USES_LAST[vm.section])
						{
							params.last = vm.filters.last ||
										  undefined;
						}

						if (vm.section === "gaps")
						{
							return LottoMaxApi.gaps(params);
						}

						if (vm.section === "shape")
						{
							return LottoMaxApi.summary(params);
						}

						return LottoMaxApi.pairs(params);
					}


					/*
					 * "1–50 era, last 100 draws, bonus number counted", from what the
					 * API actually used (so it always matches what is shown).
					 */
					function
					describe(data)
					{
						var parts = [];
						parts.push(data.era ?
								   "1–" + data.era + " era" :
								   "All eras");
						parts.push(data.last ?
								   "last " + data.draws + " draws" :
								   data.draws.toLocaleString("en-CA") + " draws");
						if (vm.section === "gaps")
						{
							parts.push(data.include_bonus ?
									   "bonus number counted" :
									   "bonus number not counted");
						}

						return parts.join(", ") + ".";
					}


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						vm.loading = true;
						vm.result = null;
						request().then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.result = data;
								vm.summary = describe(data);
							},
							function
							errorCallback(message)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.error = message;
							}
						).finally(
							function ()
							{
								if (id === requestId)
								{
									vm.loading = false;
								}
							}
						);
					}


					vm.apply = function ()
					{
						load();
					};


					vm.reset = function ()
					{
						vm.filters = {era: "",
									  includeBonus: false,
									  last: null};
						load();
					};


					/*
					 * The switch: show another section (the filters are kept).
					 */
					vm.show = function (section)
					{
						if (section === vm.section)
						{
							return ;
						}

						vm.section = section;
						load();
					};


					vm.usesBonus = function ()
					{
						return USES_BONUS[vm.section];
					};


					vm.usesLast = function ()
					{
						return USES_LAST[vm.section];
					};


					load();
				}
			]
		);
	}
)();
