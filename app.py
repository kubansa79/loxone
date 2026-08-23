"""Streamlit entrypoint for the Smart Home quotation MVP."""

from __future__ import annotations

import streamlit as st

from engine import Project, QuoteGenerator, Room


st.set_page_config(page_title="Smart Home Quote MVP", page_icon="🏠", layout="wide")
st.title("Smart Home Quote MVP")
st.caption("Szkielet automatycznego ofertowania systemów Loxone i instalacji elektrycznych")

with st.sidebar:
    st.header("Projekt")
    project_name = st.text_input("Nazwa projektu", "Dom jednorodzinny")
    room_count = st.number_input("Liczba pomieszczeń", min_value=1, max_value=30, value=4)
    uses_air = st.toggle("Czujniki obecności Air", value=False)
    cable_factor = st.slider("Zapas kabla", min_value=1.0, max_value=1.5, value=1.15, step=0.05)

st.subheader("Wywiad projektowy")
rooms: list[Room] = []
columns = st.columns(2)
for index in range(int(room_count)):
    with columns[index % 2]:
        with st.expander(f"Pomieszczenie {index + 1}", expanded=index < 2):
            room_name = st.text_input("Nazwa", f"Pomieszczenie {index + 1}", key=f"room_name_{index}")
            led_points = st.number_input("Taśmy LED 24 V", 0, 50, 0, key=f"led_{index}")
            lighting_points = st.number_input("Oświetlenie 230 V", 0, 50, 1, key=f"light_{index}")
            dimmable_points = st.number_input("Punkty ściemnialne", 0, 50, 0, key=f"dimmer_{index}")
            sockets = st.number_input("Gniazda 230 V", 0, 100, 4, key=f"socket_{index}")
            presence = st.number_input("Czujniki obecności", 0, 20, 0, key=f"presence_{index}")
            rooms.append(Room(room_name, led_points, lighting_points, dimmable_points, sockets, presence))

st.subheader("Integracje i wyposażenie")
integration_columns = st.columns(4)
with integration_columns[0]:
    heating = st.checkbox("Ogrzewanie", value=True)
    ventilation = st.checkbox("Rekuperacja")
    air_conditioning = st.checkbox("Klimatyzacja")
with integration_columns[1]:
    pv = st.checkbox("Falownik PV")
    alarm = st.checkbox("Alarm")
    ups = st.checkbox("UPS automatyki")
with integration_columns[2]:
    cameras = st.number_input("Kamery", 0, 32, 0)
    gates = st.number_input("Bramy", 0, 4, 1)
with integration_columns[3]:
    audio_zones = st.number_input("Strefy audio", 0, 16, 0)
    outdoor_lighting = st.number_input("Punkty zewnętrzne", 0, 100, 0)
    irrigation_zones = st.number_input("Strefy nawodnienia", 0, 32, 0)

if st.button("Generuj warianty oferty", type="primary", use_container_width=True):
    project = Project(
        name=project_name,
        rooms=rooms,
        heating=heating,
        ventilation=ventilation,
        air_conditioning=air_conditioning,
        pv=pv,
        alarm=alarm,
        cameras=int(cameras),
        gates=int(gates),
        audio_zones=int(audio_zones),
        outdoor_lighting_points=int(outdoor_lighting),
        irrigation_zones=int(irrigation_zones),
        uses_air=uses_air,
        ups=ups,
        cable_length_factor=cable_factor,
    )
    variants = QuoteGenerator().generate(project)
    st.subheader("Wyniki")
    tabs = st.tabs([variant.name for variant in variants])
    for tab, variant in zip(tabs, variants):
        with tab:
            st.write(variant.description)
            metric_columns = st.columns(2)
            metric_columns[0].metric("Koszt netto", f"{variant.net_cost:,.2f} PLN")
            metric_columns[1].metric("Cena netto z marżą", f"{variant.net_price:,.2f} PLN")
            dataframe = variant.to_dataframe()
            st.dataframe(dataframe, use_container_width=True, hide_index=True)
            st.download_button(
                "Pobierz CSV",
                dataframe.to_csv(index=False).encode("utf-8"),
                file_name=f"oferta_{variant.name.lower()}.csv",
                mime="text/csv",
                key=f"download_{variant.name}",
            )
            st.download_button(
                "Pobierz Markdown",
                variant.to_markdown().encode("utf-8"),
                file_name=f"oferta_{variant.name.lower()}.md",
                mime="text/markdown",
                key=f"markdown_{variant.name}",
            )
else:
    st.info("Uzupełnij wywiad i wygeneruj trzy warianty oferty.")
