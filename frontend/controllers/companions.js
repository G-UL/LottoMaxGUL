/*
 * Companions page: pick 1 to 6 numbers and see how often every other number was drawn
 * in the draws that had all of them (GET stats/companions/). The page loads as soon as
 * the picks or the filters change. A warning banner above the results always shows
 * how many draws the result is based on (see docs/SPEC.md, "Emphasized warning").
 */
(
	function ()
	{
		"use strict";
		var HIGHEST = 52;
		// Must match MAX_COMPANION_PICKS in apps/draws/stats.py.
		var MAX_PICKS = 6;


		/*
		 * [1, 2, ..., HIGHEST]: the buttons of the number picker.
		 */
		function
		allNumbers()
		{
			var numbers = [];
			for (var number = 1; number <= HIGHEST; number++)
			{
				numbers.push(number);
			}

			return numbers;
		}


		angular.module(
			"lottoMax"
		).controller(
			"CompanionsController",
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
								  includeBonus: false};
					vm.loading = false;
					vm.maxPicks = MAX_PICKS;
					vm.numbers = allNumbers();
					vm.picked = [];
					vm.result = null;


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						if (!vm.picked.length)
						{
							// Nothing to ask; also drops any answer still on its way.
							vm.loading = false;
							vm.result = null;

							return ;
						}

						vm.loading = true;
						LottoMaxApi.companions({
							era: vm.filters.era ||
								 undefined,
							include_bonus: vm.filters.includeBonus ||
										   undefined,
							numbers: vm.picked.join(",")
						}).then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.result = data;
							},
							function
							errorCallback(message)
							{
								if (id !== requestId)
								{
									return ;
								}

								vm.error = message;
								vm.result = null;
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


					function
					sortPicked()
					{
						vm.picked.sort(
							function (a,
									  b)
							{
								return a - b;
							}
						);
					}


					/*
					 * A number can be picked when it was in play in the chosen era
					 * (51 and 52 only from 2026-04-14).
					 */
					vm.isAvailable = function (number)
					{
						return !vm.filters.era ||
							   number <= Number(vm.filters.era);
					};


					vm.isFull = function ()
					{
						return vm.picked.length === MAX_PICKS;
					};


					vm.isPicked = function (number)
					{
						return vm.picked.indexOf(number) !== -1;
					};


					/*
					 * The era or bonus filter changed: drop picks the era does not
					 * have, then load again.
					 */
					vm.apply = function ()
					{
						vm.picked = vm.picked.filter(vm.isAvailable);
						load();
					};


					vm.clear = function ()
					{
						vm.picked = [];
						load();
					};


					/*
					 * Pick or unpick a number, then load. Full picks ignore new ones.
					 */
					vm.toggle = function (number)
					{
						var index = vm.picked.indexOf(number);
						if (index !== -1)
						{
							vm.picked.splice(index,
											 1);
						}
						else if (vm.picked.length < MAX_PICKS)
						{
							vm.picked.push(number);
							sortPicked();
						}
						else
						{
							return ;
						}

						load();
					};


					/*
					 * "7 was", "7 and 18 were both", "7, 18 and 30 were all": the start
					 * of the sentence about the sample.
					 */
					vm.pickedText = function ()
					{
						var numbers = vm.result.numbers;
						var last = numbers[numbers.length - 1];
						if (numbers.length === 1)
						{
							return last + " was";
						}

						return numbers.slice(0,
											 -1).join(", ") +
								" and " +
								last +
							   (numbers.length === 2 ?
								" were both" :
								" were all");
					};


					/*
					 * True when the sample is too small to mean anything
					 * (fewer than small_sample_below draws).
					 */
					vm.isSmallSample = function ()
					{
						return Boolean(vm.result) &&
							   vm.result.sample < vm.result.small_sample_below;
					};
				}
			]
		);
	}
)();
