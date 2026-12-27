/*
 * Draws page: the draw list (GET draws/) with era and date filters and paging.
 */
(
	function ()
	{
		"use strict";
		// Must match REST_FRAMEWORK["PAGE_SIZE"] in config/settings.py.
		var PAGE_SIZE = 20;
		// Pages shown on each side of the current page in the pager.
		var PAGE_WINDOW = 2;


		/*
		 * The pager buttons: the first and last page, and PAGE_WINDOW pages around
		 * the current one. null marks a gap ("…"). For page 6 of 65:
		 * [1, null, 4, 5, 6, 7, 8, null, 65]. A gap of one page shows that page.
		 */
		function
		pageItems(current,
				  total)
		{
			var items = [];
			var previous = 0;
			for (var page = 1; page <= total; page++)
			{
				if (page === 1 ||
					page === total ||
					(current - PAGE_WINDOW <= page &&
					 page <= current + PAGE_WINDOW))
				{
					if (previous + 2 === page)
					{
						items.push(previous + 1);
					}
					else if (previous + 2 < page)
					{
						items.push(null);
					}

					items.push(page);
					previous = page;
				}
			}

			return items;
		}


		angular.module(
			"lottoMax"
		).controller(
			"DrawsController",
			[
				"$filter",
				"LottoMaxApi",
				function ($filter,
						  LottoMaxApi)
				{
					var vm = this;
					// Only the newest request may update the page (fast clicks).
					var requestId = 0;
					vm.count = 0;
					vm.error = null;
					vm.eras = [{label: "All eras",
								value: ""},
							   {label: "1–52 (2026-04-14 onward)",
								value: "52"},
							   {label: "1–50 (2019-05-14 to 2026-04-13)",
								value: "50"},
							   {label: "1–49 (2009-09-25 to 2019-05-13)",
								value: "49"}];
					vm.filters = {era: "",
								  from: null,
								  to: null};
					vm.jumpTo = null;
					vm.loading = false;
					vm.page = 1;
					// Kept in a variable, not built by a function in the view:
					// a new array on every digest would loop ng-repeat forever.
					vm.pageItems = [];
					vm.results = [];
					vm.totalPages = 0;


					/*
					 * Date input value (a Date or null) -> "YYYY-MM-DD", or
					 * undefined so that $http leaves the parameter out.
					 */
					function
					isoDate(value)
					{
						if (!value)
						{
							return undefined;
						}

						return $filter("date")(value,
											   "yyyy-MM-dd");
					}


					function
					load()
					{
						var id = ++requestId;
						vm.error = null;
						vm.loading = true;
						LottoMaxApi.draws({
							era: vm.filters.era ||
								 undefined,
							from: isoDate(vm.filters.from),
							page: vm.page,
							to: isoDate(vm.filters.to)
						}).then(
							function
							successCallback(data)
							{
								if (id !== requestId)
								{
									return;
								}

								vm.count = data.count;
								vm.results = data.results;
								vm.totalPages = Math.ceil(data.count / PAGE_SIZE);
								vm.pageItems = pageItems(vm.page,
														 vm.totalPages);
							},
							function
							errorCallback(message)
							{
								if (id !== requestId)
								{
									return;
								}

								vm.count = 0;
								vm.error = message;
								vm.pageItems = [];
								vm.results = [];
								vm.totalPages = 0;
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


					/*
					 * "Showing 21–40 of 1,297": the first and last row numbers on this page.
					 */
					vm.firstRow = function ()
					{
						return (vm.page - 1) * PAGE_SIZE + 1;
					};


					vm.lastRow = function ()
					{
						return (vm.page - 1) * PAGE_SIZE + vm.results.length;
					};


					vm.apply = function ()
					{
						vm.page = 1;
						load();
					};


					vm.reset = function ()
					{
						vm.filters = {
							era: "",
							from: null,
							to: null
						};
						vm.apply();
					};


					/*
					 * Go to page n (1 to totalPages). Used by the pager buttons
					 * and the "Go to page" box; other values are ignored.
					 */
					vm.goTo = function (n)
					{
						n = parseInt(n,
									 10);
						if (isNaN(n) ||
							n < 1 ||
							vm.totalPages < n ||
							n === vm.page ||
							vm.loading)
						{
							return;
						}

						vm.jumpTo = null;
						vm.page = n;
						load();
					};


					load();
				}
			]
		);
	}
)();
