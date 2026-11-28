from lazarus.checks import run_check
from lazarus.config import Check, Host
from lazarus.detection import INCIDENT_TYPES, check_key

DFI = """Filesystem     Inodes   IUsed IFree IUse% Mounted on
/dev/sda1     6553600 6422528 131072   98% /
"""
# btrfs and some others print "-" for IUse%: there is no inode limit to measure
DFI_NONE = """Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/sdb1           0     0     0     - /data
"""


def host():
    return Host(name="h", address="10.0.0.1", ssh_user="ops", checks=[])


def inodes(**kw):
    return Check(type="inodes", path=kw.pop("path", "/"), **kw)


def test_runs_df_pi_on_the_path_and_fails_past_the_limit():
    seen = []

    def runner(a, u, command, t):
        seen.append(command)
        return 0, DFI

    res = run_check(host(), inodes(max_percent=90), runners={"inodes": runner})
    assert seen == ["df -Pi /"]
    assert res.ok is False and res.unknown is False
    assert res.detail == {"path": "/", "used_percent": 98, "max_percent": 90}


def test_under_the_limit_is_ok():
    res = run_check(host(), inodes(max_percent=99), runners={"inodes": lambda a, u, c, t: (0, DFI)})
    assert res.ok is True


def test_a_filesystem_with_no_inode_count_is_unknown_not_healthy():
    res = run_check(
        host(), inodes(path="/data"), runners={"inodes": lambda a, u, c, t: (0, DFI_NONE)}
    )
    assert res.ok is False and res.unknown is True


def test_opens_its_own_incident_apart_from_the_disk_check():
    assert INCIDENT_TYPES["inodes"] == "inodes_full"
    assert check_key(inodes()) != check_key(Check(type="disk", path="/"))
