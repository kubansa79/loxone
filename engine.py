"""Core domain model and quote calculations for Smart Home projects."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


@dataclass
class Room:
    """Describe quantities collected for one room."""

    name: str
    led_points: int = 0
    lighting_points: int = 0
    dimmable_points: int = 0
    sockets_230v: int = 0
    presence_sensors: int = 0


@dataclass
class Project:
    """Input data for a residential automation project."""

    name: str
    rooms: list[Room] = field(default_factory=list)
    heating: bool = False
    ventilation: bool = False
    air_conditioning: bool = False
    pv: bool = False
    alarm: bool = False
    cameras: int = 0
    gates: int = 0
    audio_zones: int = 0
    outdoor_lighting_points: int = 0
    irrigation_zones: int = 0
    uses_air: bool = False
    ups: bool = False
    cable_length_factor: float = 1.15

    @property
    def total_led_points(self) -> int:
        """Return the number of 24 V LED points."""
        return sum(room.led_points for room in self.rooms)

    @property
    def total_lighting_points(self) -> int:
        """Return the number of conventional 230 V lighting points."""
        return sum(room.lighting_points for room in self.rooms)

    @property
    def total_dimmable_points(self) -> int:
        """Return the number of dimmable lighting points."""
        return sum(room.dimmable_points for room in self.rooms)

    @property
    def total_sockets(self) -> int:
        """Return the total number of 230 V sockets."""
        return sum(room.sockets_230v for room in self.rooms)

    @property
    def total_presence_sensors(self) -> int:
        """Return the number of presence sensors."""
        return sum(room.presence_sensors for room in self.rooms)


@dataclass(frozen=True)
class QuoteLine:
    """One priced item in a quote."""

    category: str
    code: str
    name: str
    quantity: float
    unit: str
    unit_price: float

    @property
    def total(self) -> float:
        """Return line total before margin and VAT."""
        return round(self.quantity * self.unit_price, 2)


@dataclass
class QuoteVariant:
    """A quote variant containing priced lines and a summary."""

    name: str
    description: str
    lines: list[QuoteLine]
    margin: float

    @property
    def net_cost(self) -> float:
        """Return the sum of all line totals."""
        return round(sum(line.total for line in self.lines), 2)

    @property
    def net_price(self) -> float:
        """Return cost increased by the configured margin."""
        return round(self.net_cost * (1 + self.margin), 2)

    def to_dataframe(self) -> pd.DataFrame:
        """Convert quote lines to a CSV-friendly dataframe."""
        return pd.DataFrame([
            {
                "Kategoria": line.category,
                "Kod": line.code,
                "Pozycja": line.name,
                "Ilosc": line.quantity,
                "Jednostka": line.unit,
                "Cena jednostkowa netto": line.unit_price,
                "Wartosc netto": line.total,
            }
            for line in self.lines
        ])

    def to_markdown(self) -> str:
        """Convert the quote to a Markdown offer draft."""
        lines = [f"# Oferta {self.name}", "", self.description, "", "| Kategoria | Pozycja | Ilosc | Jedn. | Wartość netto |", "|---|---|---:|---|---:|"]
        lines.extend(
            f"| {line.category} | {line.name} | {line.quantity:g} | {line.unit} | {line.total:,.2f} PLN |"
            for line in self.lines
        )
        lines.extend(["", f"**Koszt netto:** {self.net_cost:,.2f} PLN", f"**Cena netto z marżą:** {self.net_price:,.2f} PLN"])
        return "\n".join(lines)


class QuoteGenerator:
    """Build three quote variants from a project and YAML price list."""

    def __init__(self, config_path: str | Path = "config.yaml") -> None:
        self.config = self._load_config(config_path)

    @staticmethod
    def _load_config(config_path: str | Path) -> dict[str, Any]:
        """Load and validate the YAML configuration."""
        with Path(config_path).open("r", encoding="utf-8") as config_file:
            config = yaml.safe_load(config_file) or {}
        for section in ("cables", "labor", "hardware"):
            if section not in config:
                raise ValueError(f"Brak sekcji '{section}' w konfiguracji.")
        return config

    def _price(self, section: str, code: str) -> float:
        value = self.config[section][code]
        return float(value if isinstance(value, (int, float)) else value["price"])

    def _name(self, section: str, code: str) -> str:
        value = self.config[section][code]
        return str(value.get("name", code)) if isinstance(value, dict) else code

    def _line(self, category: str, section: str, code: str, quantity: float, unit: str = "szt.") -> QuoteLine:
        return QuoteLine(category, code, self._name(section, code), quantity, unit, self._price(section, code))

    def _base_lines(self, project: Project) -> list[QuoteLine]:
        """Calculate shared material, labor, cable, and integration lines."""
        cable_factor = project.cable_length_factor
        lines = [
            self._line("Oświetlenie", "labor", "lighting_point", project.total_lighting_points),
            self._line("Oświetlenie", "labor", "led_point", project.total_led_points),
            self._line("Oświetlenie", "labor", "dimmable_point", project.total_dimmable_points),
            self._line("Gniazda", "labor", "socket_point", project.total_sockets),
            self._line("Rozdzielnica", "labor", "distribution_board_assembly", 1),
            self._line("Loxone", "labor", "loxone_commissioning", 1),
            self._line("Kable", "cables", "yky_3x2_5", project.total_sockets * 8 * cable_factor, "m"),
            self._line("Kable", "cables", "loxone_tree", max(project.total_presence_sensors * 15 * cable_factor, 0), "m"),
            self._line("Aparatura", "hardware", "miniserver", 1),
            self._line("Aparatura", "hardware", "circuit_breaker", max(1, (project.total_sockets + 7) // 8)),
            self._line("Aparatura", "hardware", "rcd", 1),
        ]
        if project.total_lighting_points + project.total_led_points:
            lines.append(self._line("Kable", "cables", "loxone_tree", (project.total_lighting_points + project.total_led_points) * 10 * cable_factor, "m"))
        if project.total_dimmable_points:
            lines.append(self._line("Aparatura", "hardware", "dimmer_extension", 1))
        if project.total_presence_sensors:
            sensor_code = "air_presence_sensor" if project.uses_air else "tree_presence_sensor"
            lines.append(self._line("Czujniki", "hardware", sensor_code, project.total_presence_sensors))
        return lines

    def generate(self, project: Project) -> list[QuoteVariant]:
        """Return Economy, Comfort, and Premium variants."""
        base = self._base_lines(project)
        variants: list[QuoteVariant] = []
        options = {
            "Ogrzewanie": (project.heating, "heating_interface"),
            "Rekuperacja": (project.ventilation, "ventilation_interface"),
            "Klimatyzacja": (project.air_conditioning, "air_conditioning_interface"),
            "PV": (project.pv, "pv_interface"),
            "Alarm": (project.alarm, "alarm_panel"),
            "Kamery": (project.cameras > 0, "camera"),
            "Bramy": (project.gates > 0, "gate_relay"),
            "Audio": (project.audio_zones > 0, "audio_server"),
            "Nawodnienie": (project.irrigation_zones > 0, "irrigation_extension"),
            "UPS": (project.ups, "ups"),
        }
        for name, description, margin, extras in (
            ("Economy", "Podstawowa automatyka i sterowanie", 0.12, {"Alarm", "Bramy"}),
            ("Comfort", "Rozszerzone integracje i czujniki", 0.20, {"Alarm", "Bramy", "Ogrzewanie", "Rekuperacja", "Kamery", "UPS"}),
            ("Premium", "Kompletny system Smart Home", 0.30, set(options)),
        ):
            lines = list(base)
            for label, (enabled, code) in options.items():
                if enabled and label in extras:
                    quantity = project.cameras if label == "Kamery" else (project.irrigation_zones / 8 if label == "Nawodnienie" else 1)
                    lines.append(self._line("Integracje", "hardware", code, quantity))
                    if label in {"Ogrzewanie", "Rekuperacja", "PV"}:
                        lines.append(self._line("Integracje", "labor", "integration", 1))
            if name == "Premium":
                lines.append(self._line("Loxone", "hardware", "tree_extension", max(1, (project.total_presence_sensors + 9) // 10)))
                if project.outdoor_lighting_points:
                    lines.append(self._line("Oświetlenie zewnętrzne", "labor", "lighting_point", project.outdoor_lighting_points))
                if project.outdoor_lighting_points:
                    lines.append(self._line("Kable", "cables", "yky_3x2_5", project.outdoor_lighting_points * 12 * project.cable_length_factor, "m"))
            variants.append(QuoteVariant(name, description, lines, margin))
        return variants

    @staticmethod
    def fetch_current_hardware_prices() -> dict[str, float]:
        """Placeholder for a future Loxone API or JSON price importer."""
        return {}
