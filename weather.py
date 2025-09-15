import requests
from dash import Dash, dcc, html
import plotly.graph_objects as go
from dotenv import load_dotenv
import os
from datetime import datetime, timedelta, timezone

# Učitavanje tokena iz .env fajla
load_dotenv()
API_KEY = os.getenv("OPENWEATHERMAP_TOKEN")

CITIES = ["Eindhoven", "Amsterdam", "Rotterdam", "Thessaloniki"]

# Funkcija za boju prema temperaturi
def temp_to_color(temp):
    if temp <= 0:
        return '#00BFFF'
    elif temp <= 10:
        return '#1E90FF'
    elif temp <= 20:
        return '#FFD700'
    elif temp <= 30:
        return '#FF8C00'
    else:
        return '#FF4500'

# Funkcija za 5-dnevnu prognozu po danima sa timezone-aware datumima i ikonama
def get_forecast(city):
    URL = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(URL)
    if response.status_code != 200:
        print(f"Failed to fetch data for {city}: {response.status_code}")
        return [], [], [], [], []

    data = response.json()
    daily_data = {}
    timezone_offset = data['city']['timezone']  # u sekundama

    for item in data['list']:
        # Koristimo timezone-aware datetime
        dt = datetime.fromtimestamp(item['dt'], tz=timezone.utc) + timedelta(seconds=timezone_offset)
        date = dt.date().isoformat()
        temp = item['main']['temp']
        desc = item['weather'][0]['description']
        icon = f"http://openweathermap.org/img/wn/{item['weather'][0]['icon']}@2x.png"

        if date not in daily_data:
            daily_data[date] = {'temps': [], 'descriptions': [], 'icons': []}
        daily_data[date]['temps'].append(temp)
        daily_data[date]['descriptions'].append(desc)
        daily_data[date]['icons'].append(icon)

    # Uzmi 5 dana od danas po lokalnom vremenu
    today = (datetime.now(tz=timezone.utc) + timedelta(seconds=timezone_offset)).date()
    days, temps, descriptions, icons = [], [], [], []
    for i in range(5):
        day = (today + timedelta(days=i)).isoformat()
        if day in daily_data:
            values = daily_data[day]
            days.append(day)
            temps.append(sum(values['temps']) / len(values['temps']))
            descriptions.append(max(set(values['descriptions']), key=values['descriptions'].count))
            icons.append(max(set(values['icons']), key=values['icons'].count))
        else:
            days.append(day)
            temps.append(None)
            descriptions.append("No data")
            icons.append("")

    return days, temps, descriptions, icons

# Priprema podataka za sve gradove
city_data = {}
for city in CITIES:
    days, temps, descriptions, icons = get_forecast(city)
    colors = [temp_to_color(t) if t is not None else '#D3D3D3' for t in temps]  # siva za nedostajuće
    city_data[city] = {
        "days": days,
        "temps": temps,
        "descriptions": descriptions,
        "icons": icons,
        "colors": colors
    }

# Inicijalizacija Dash aplikacije
app = Dash(__name__)

# Layout sa grafovima za sve gradove
app.layout = html.Div([
    html.H1("5-Day Weather Forecast Dashboard - Multi-City"),
    html.Div([
        dcc.Graph(
            id=f'graph-{i}',
            figure=go.Figure(
                data=[
                    go.Bar(
                        x=city_data[city]["days"],
                        y=city_data[city]["temps"],
                        marker_color=city_data[city]["colors"],
                        text=city_data[city]["descriptions"],
                        textposition='auto',
                        hovertemplate="%{x}<br>Temp: %{y:.1f}°C<br>%{text}<extra></extra>"
                    )
                ],
                layout=go.Layout(
                    title=city,
                    yaxis_title="Temperature (°C)",
                    template="plotly_white",
                    height=400,
                    images=[
                        dict(
                            source=icon,
                            x=day,
                            y=temp + 2 if temp is not None else 0,
                            xref="x",
                            yref="y",
                            sizex=0.5,
                            sizey=5,
                            xanchor="center",
                            yanchor="bottom",
                            layer="above"
                        )
                        for day, temp, icon in zip(city_data[city]["days"], city_data[city]["temps"], city_data[city]["icons"])
                        if icon
                    ]
                )
            )
        )
        for i, city in enumerate(CITIES)
    ], style={'display': 'grid', 'grid-template-columns': 'repeat(auto-fit, minmax(400px, 1fr))', 'gap': '20px'})
])

if __name__ == "__main__":
    app.run(debug=True)





