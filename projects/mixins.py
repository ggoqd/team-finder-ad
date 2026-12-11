"""Общие миксины для списочных страниц."""

from __future__ import annotations

from django.core.paginator import EmptyPage, PageNotAnInteger
from django.views.generic.list import MultipleObjectMixin


class SafePaginationMixin(MultipleObjectMixin):
    """Не отдавать 404, если номер страницы вне диапазона.

    Стандартный ``ListView`` возвращает 404 при ``?page=999`` или
    ``?page=abc``. Для пользователя это выглядит как «сайт сломался»,
    поэтому показываем первую/последнюю страницу.
    """

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page_kwarg = self.page_kwarg
        page = self.kwargs.get(page_kwarg) or self.request.GET.get(page_kwarg) or 1

        try:
            page_number = int(page)
        except (TypeError, ValueError):
            page_number = 1

        try:
            page = paginator.page(page_number)
        except EmptyPage:
            page = paginator.page(paginator.num_pages or 1)
        except PageNotAnInteger:
            page = paginator.page(1)

        return (
            paginator,
            page,
            page.object_list,
            page.has_other_pages(),
        )
