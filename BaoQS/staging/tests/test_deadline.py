from datetime import datetime
from zoneinfo import ZoneInfo

from staging.store import report_editable


VN = ZoneInfo("Asia/Ho_Chi_Minh")


def test_regular_user_cannot_edit_at_or_after_eight():
    actor = {"superadmin": False}
    assert report_editable(actor, datetime(2026, 11, 27, 7, 59, tzinfo=VN))
    assert not report_editable(actor, datetime(2026, 11, 27, 8, 0, tzinfo=VN))
    assert not report_editable(actor, datetime(2026, 11, 27, 12, 0, tzinfo=VN))


def test_only_superadmin_keeps_editing_after_eight():
    actor = {"superadmin": True}
    assert report_editable(actor, datetime(2026, 11, 27, 8, 0, tzinfo=VN))
