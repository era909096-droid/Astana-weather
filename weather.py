import os
from collections import defaultdict
from datetime import datetime
import requests


class AstanaWeather:
    def __init__(self, api_key: str, lat: float = 51.1694, lon: float = 71.4491):
        self.lat = lat
        self.lon = lon
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"

    def _fetch(self, endpoint: str) -> dict:
        params = {
            "lat": self.lat,
            "lon": self.lon,
            "appid": self.api_key,
            "units": "metric",
            "lang": "ru",
        }
        response = requests.get(f"{self.base_url}/{endpoint}", params=params, timeout=10)
        response.raise_for_status()
        return response.json()

    def get_current_weather(self) -> dict:
        data = self._fetch("weather")
        return {
            "temp": round(data["main"]["temp"]),
            "feels_like": round(data["main"]["feels_like"]),
            "humidity": data["main"]["humidity"],
            "pressure_mmhg": round(data["main"]["pressure"] * 0.75006),
            "wind_speed": data["wind"]["speed"],
            "description": data["weather"][0]["description"].capitalize(),
            "icon": data["weather"][0]["icon"],
        }

    def get_forecast_by_days(self) -> list[dict]:
        data = self._fetch("forecast")
        grouped: dict[str, list[dict]] = defaultdict(list)

        for item in data["list"]:
            dt_obj = datetime.fromtimestamp(item["dt"])
            day_key = dt_obj.strftime("%Y-%m-%d")
            grouped[day_key].append({
                "dt_obj": dt_obj,
                "temp_min": item["main"]["temp_min"],
                "temp_max": item["main"]["temp_max"],
                "wind_speed": item["wind"]["speed"],
                "description": item["weather"][0]["description"].capitalize(),
                "icon": item["weather"][0]["icon"],
            })

        daily_forecast = []
        for day_key in sorted(grouped.keys()):
            entries = grouped[day_key]
            temp_min = round(min(e["temp_min"] for e in entries))
            temp_max = round(max(e["temp_max"] for e in entries))
            max_wind = max(e["wind_speed"] for e in entries)
            midday_entry = min(entries, key=lambda e: abs(e["dt_obj"].hour - 12))
            date_label = entries[0]["dt_obj"].strftime("%d.%m (%a)")

            daily_forecast.append({
                "date": date_label,
                "temp_min": temp_min,
                "temp_max": temp_max,
                "wind_speed": max_wind,
                "description": midday_entry["description"],
                "icon": midday_entry["icon"],
            })

        return daily_forecast

    def generate_html(self) -> str:
        current = self.get_current_weather()
        daily_forecast = self.get_forecast_by_days()

        forecast_days_html = "".join(
            f"""
            <div class="forecast-item">
                <span class="day"><strong>{day['date']}</strong></span>
                <span class="desc">
                    <img src="https://openweathermap.org/img/wn/{day['icon']}.png" alt="">
                    {day['description']}
                </span>
                <span class="temps">
                    <span class="min">мин {day['temp_min']}°C</span> /
                    <span class="max"><strong>макс {day['temp_max']}°C</strong></span>
                    <span class="wind">· ветер до {day['wind_speed']} м/с</span>
                </span>
            </div>
            """
            for day in daily_forecast
        )

        html_template = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Погода в Астане</title>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f0f2f5; color: #333; margin: 0; }}
        .container {{ max-width: 800px; margin: 0 auto; padding: 20px; }}
        .card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); }}
        h1, h2 {{ color: #2c3e50; margin-top: 0; }}
        .current-header {{ display: flex; align-items: center; gap: 15px; }}
        .current-temp {{ font-size: 3em; font-weight: bold; }}
        .details {{ display: flex; flex-wrap: wrap; gap: 15px; margin-top: 15px; color: #555; }}
        .forecast-item {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #eee; }}
        .forecast-item:last-child {{ border-bottom: none; }}
        .day {{ min-width: 110px; }}
        .desc {{ display: flex; align-items: center; gap: 8px; flex: 1; }}
        .desc img {{ width: 32px; height: 32px; }}
        .temps {{ text-align: right; white-space: nowrap; }}
        .min {{ color: #3b82f6; }}
        .max {{ color: #dc2626; }}
        .wind {{ color: #666; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Погода в Астане</h1>
        
        <div class="card">
            <h2>Сейчас</h2>
            <div class="current-header">
                <img src="https://openweathermap.org/img/wn/{icon}@2x.png" alt="{description}">
                <div class="current-temp">{current_temp}°C</div>
            </div>
            <p>{description}</p>
            <div class="details">
                <span>Ощущается как: <strong>{feels_like}°C</strong></span>
                <span>Влажность: <strong>{humidity}%</strong></span>
                <span>Давление: <strong>{pressure} мм рт. ст.</strong></span>
                <span>Ветер: <strong>{wind_speed} м/с</strong></span>
            </div>
        </div>

        <div class="card">
            <h2>Прогноз по дням</h2>
            {forecast_days_html}
        </div>
    </div>
</body>
</html>"""

        return html_template.format(
            icon=current["icon"],
            current_temp=current["temp"],
            description=current["description"],
            feels_like=current["feels_like"],
            humidity=current["humidity"],
            pressure=current["pressure_mmhg"],
            wind_speed=current["wind_speed"],
            forecast_days_html=forecast_days_html,
        )


if __name__ == "__main__":
    api_key = os.getenv("OPENWEATHER_API_KEY")
    weather = AstanaWeather(api_key=api_key)
    html_content = weather.generate_html()

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    print("HTML файл создан: index.html")
          
