"""R02. Contract charges are assessed once, independently of estimated arrivals."""

from dataclasses import dataclass, field
from math import isfinite


def identifier(key):
    return type(key) is str and 0 < len(key.strip()) <= 96


def validate_contract(topic, data):
    if not identifier(data["shipment"]):
        raise ValueError
    if topic == "contract":
        if set(data) - {"customer", "makeup"} != {
            "shipment",
            "dock",
            "required",
            "cutoff",
            "partial",
            "miss_fee",
            "short_fee",
        }:
            raise ValueError
        if not identifier(data["dock"]) or type(data["partial"]) is not bool:
            raise ValueError
        if type(data["cutoff"]) is not int or not 0 <= data["cutoff"] < 10**15:
            raise ValueError
        if "customer" in data and not identifier(data["customer"]):
            raise ValueError
        if "makeup" in data and (
            type(data["makeup"]) is not int or not data["cutoff"] < data["makeup"] < 10**15
        ):
            raise ValueError
        if not isinstance(data["required"], dict) or not data["required"]:
            raise ValueError
        if not all(identifier(k) and identifier(p) for k, p in data["required"].items()):
            raise ValueError
        if len(set(data["required"].values())) != len(data["required"]):
            raise ValueError
        for n in (data["short_fee"], data["miss_fee"]):
            if type(n) not in (float, int) or not isfinite(n) or not 0 <= n <= 1e9:
                raise ValueError
    elif topic == "eta":
        if set(data) != {"shipment", "eta", "version"} or any(
            type(n) is not int or not 0 <= n < 10**15 for n in (data["eta"], data["version"])
        ):
            raise ValueError
    elif set(data) != {"shipment", "pallet"} or not identifier(data["pallet"]):
        raise ValueError


@dataclass
class Shipment:
    shipment: str
    dock: str
    required: dict
    cutoff: int
    partial: bool
    miss_fee: float
    short_fee: float
    version: int = -1
    eta: int | None = None
    staged: dict = field(default_factory=dict)
    loaded: dict = field(default_factory=dict)
    closed: bool = False
    customer: str = ""
    makeup: int | None = None

    def estimate(self):
        return self.tariff(self.loaded)

    def tariff(self, confirmed):
        """One fee for the entire commitment, for actual and counterfactual settlement."""
        missing = set(self.required.values()) - set(confirmed)
        if not missing:
            return "full", 0
        if self.partial and len(missing) < len(self.required):
            return "partial", len(missing) * self.short_fee
        return "miss", self.miss_fee


class Ledger:
    def __init__(self):
        self.shipments = {}
        self.by_order = {}
        self.pallets = set()

    def outstanding(self):
        return {
            key
            for s in self.shipments.values()
            for key, pallet in s.required.items()
            if pallet not in s.loaded
        }

    def receive(self, topic, data, t):
        sid = data["shipment"]
        s = self.shipments.get(sid)
        if topic == "contract":
            if (
                s
                or self.by_order.keys() & data["required"].keys()
                or self.pallets.intersection(data["required"].values())
                or data["cutoff"] < t
            ):
                return False
            s = Shipment(**data)
            self.shipments[sid] = s
            self.by_order.update({k: s for k in s.required})
            self.pallets.update(s.required.values())
            return True
        if not s or s.closed:
            return False
        if topic == "eta":
            if data["version"] <= s.version:
                return False
            s.eta, s.version = data["eta"], data["version"]
            return True
        p = data["pallet"]
        if p not in s.staged or p in s.loaded or t > s.cutoff:
            return False
        s.loaded[p] = t
        return True

    def close_due(self, t):
        for s in self.shipments.values():
            if s.closed or (t < s.cutoff and len(s.loaded) < len(s.required)):
                continue
            s.closed = True
            reason, fee = s.estimate()
            yield dict(
                shipment=s.shipment,
                dock=s.dock,
                reason=reason,
                fee=fee,
                cutoff=s.cutoff,
                eta=s.eta,
                version=s.version,
                required=dict(s.required),
                staged=dict(s.staged),
                loaded=dict(s.loaded),
                missing=sorted(set(s.required.values()) - s.loaded.keys()),
            )
