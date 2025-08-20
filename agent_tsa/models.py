from dataclasses import dataclass


@dataclass
class Resource:
    name: str
    type: str
    label: str
    container: str


@dataclass
class Connection:
    from_name: str
    to_name: str
    style: str
    label: str


__all__ = [
    "Resource",
    "Connection",
]
