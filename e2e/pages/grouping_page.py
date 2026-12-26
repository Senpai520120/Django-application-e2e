"""Grouping of a table file: /files/grouping/?path=...

Opens by itself after a single table file is uploaded, or from the
"Grouping" link next to a table file in the list.
"""

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class GroupingPage(BasePage):
    path = "/files/grouping/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        # "Grouping: sales.csv"
        self.heading = page.get_by_role("heading", name="Grouping:")
        # The names of the columns of the file, in the order of the file.
        self.column_names = page.get_by_test_id("column").get_by_role("rowheader")
        self.save_button = page.get_by_role("button", name="Save and process")
        self.error_messages = page.get_by_role("alert")

    def group_by(self, column: str) -> Locator:
        """The radio button that picks the column to group by."""
        return self.page.get_by_label(f"Group by {column}", exact=True)

    def aggregation(self, op: str, column: str) -> Locator:
        """The checkbox of one op for one column, for example sum of clicks.

        A text column has no checkbox for sum, avg, min and max at all.
        """
        return self.page.get_by_label(f"{op} of {column}", exact=True)

    def choose(self, group_by: str, *aggregations: tuple[str, str]) -> None:
        """Pick the column, tick the given (op, column) pairs and save.

        Boxes that are ticked but not listed are left as they are.
        """
        self.group_by(group_by).check()
        for op, column in aggregations:
            self.aggregation(op, column).check()
        self.click_and_load(self.save_button)
