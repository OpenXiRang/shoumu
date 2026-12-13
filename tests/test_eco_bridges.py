"""OpenXiRang 外部生态桥接目录（Chipyard / LiteX / OpenTitan / PULP）结构验证。"""
import pathlib
import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_eco_bridge_catalogs_and_manifests():
    ecos = ("chipyard", "litex", "opentitan", "pulp")
    for name in ecos:
        edir = ROOT / "eco" / name
        assert (edir / "ip.yaml").is_file(), f"missing {name}/ip.yaml"
        assert (edir / "catalog.yaml").is_file(), f"missing {name}/catalog.yaml"
        ip = yaml.safe_load((edir / "ip.yaml").read_text(encoding="utf-8"))
        assert ip.get("name") == name
        cat = yaml.safe_load((edir / "catalog.yaml").read_text(encoding="utf-8"))
        assert isinstance(cat, dict) and len(cat) >= 1
        rtl_dir = edir / "rtl"
        assert rtl_dir.is_dir() and any(rtl_dir.iterdir()), f"missing rtl in eco/{name}"
