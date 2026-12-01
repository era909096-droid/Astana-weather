import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import requests


ASTANA_TZ = timezone(timedelta(hours=5))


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
            "temp_min": round(data["main"]["temp_min"]),
            "temp_max": round(data["main"]["temp_max"]),
            "feels_like": round(data["main"]["feels_like"]),
            "humidity": data["main"]["humidity"],
            "pressure_mmhg": round(data["main"]["pressure"] * 0.75006),
            "wind_speed": round(data["wind"]["speed"], 1),
            "clouds": data.get("clouds", {}).get("all", 0),
            "description": data["weather"][0]["description"].capitalize(),
            "icon": data["weather"][0]["icon"],
        }

    def get_forecast_data(self) -> tuple[list[dict], list[dict]]:
        data = self._fetch("forecast")
        grouped: dict[str, list[dict]] = defaultdict(list)
        hourly_items: list[dict] = []

        for idx, item in enumerate(data["list"]):
            dt_obj = datetime.fromtimestamp(item["dt"], tz=ASTANA_TZ)
            day_key = dt_obj.strftime("%Y-%m-%d")
            entry = {
                "dt_obj": dt_obj,
                "temp": round(item["main"]["temp"]),
                "temp_min": item["main"]["temp_min"],
                "temp_max": item["main"]["temp_max"],
                "wind_speed": item["wind"]["speed"],
                "description": item["weather"][0]["description"].capitalize(),
                "icon": item["weather"][0]["icon"],
            }
            grouped[day_key].append(entry)

            if idx < 10:
                hourly_items.append({
                    "time": dt_obj.strftime("%H:%M"),
                    "temp": entry["temp"],
                    "icon": entry["icon"],
                    "description": entry["description"],
                })

        weekdays_ru = {
            0: "Пн",
            1: "Вт",
            2: "Ср",
            3: "Чт",
            4: "Пт",
            5: "Сб",
            6: "Вс",
        }

        daily_forecast = []
        for day_key in sorted(grouped.keys()):
            entries = grouped[day_key]
            temp_min = round(min(e["temp_min"] for e in entries))
            temp_max = round(max(e["temp_max"] for e in entries))
            max_wind = round(max(e["wind_speed"] for e in entries), 1)
            midday_entry = min(entries, key=lambda e: abs(e["dt_obj"].hour - 12))

            first_dt = entries[0]["dt_obj"]
            wd = weekdays_ru[first_dt.weekday()]
            date_label = f"{first_dt.strftime('%d.%m')} · {wd}"

            daily_forecast.append({
                "date": date_label,
                "temp_min": temp_min,
                "temp_max": temp_max,
                "wind_speed": max_wind,
                "description": midday_entry["description"],
                "icon": midday_entry["icon"],
            })

        return hourly_items, daily_forecast

    def generate_html(self) -> str:
        current = self.get_current_weather()
        hourly_items, daily_forecast = self.get_forecast_data()
        updated_at = datetime.now(ASTANA_TZ).strftime("%d.%m.%Y · %H:%M")

        hourly_html = "".join(
            f"""
            <div class="hour-slot">
                <div class="hour-time">{slot['time']}</div>
                <img class="hour-icon" src="https://openweathermap.org/img/wn/{slot['icon']}.png" alt="{slot['description']}">
                <div class="hour-temp">{slot['temp']}°C</div>
            </div>
            """
            for slot in hourly_items
        )

        daily_html = "".join(
            f"""
            <div class="day-row">
                <div class="day-date">{day['date']}</div>
                <div class="day-cond">
                    <img src="https://openweathermap.org/img/wn/{day['icon']}.png" alt="{day['description']}">
                    <span>{day['description']}</span>
                </div>
                <div class="day-wind">Ветер до {day['wind_speed']} м/с</div>
                <div class="day-temps">
                    <span class="t-min">{day['temp_min']}°</span>
                    <span class="t-sep">/</span>
                    <span class="t-max">{day['temp_max']}°</span>
                </div>
            </div>
            """
            for day in daily_forecast
        )

        html_template = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Астана — Погода</title>
    <style>
        :root {{
            --bg: #09090b;
            --surface: #111114;
            --surface-2: #16161a;
            --border: #27272a;
            --text: #f4f4f5;
            --muted: #a1a1aa;
            --cold: #60a5fa;
            --hot: #f87171;
        }}

        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            background: var(--bg);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Arial, sans-serif;
            min-height: 100vh;
        }}

        .wrap {{
            max-width: 1080px;
            margin: 0 auto;
            padding: 20px 16px 40px;
        }}

        .header {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: baseline;
            gap: 8px 16px;
            margin-bottom: 16px;
        }}

        .title {{
            margin: 0;
            font-size: 1.35rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}

        .meta {{
            font-size: 0.85rem;
            color: var(--muted);
        }}

        .panel {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            margin-bottom: 14px;
            overflow: hidden;
        }}

        .current-grid {{
            display: grid;
            grid-template-columns: minmax(240px, 320px) 1fr;
            gap: 20px;
            padding: 20px;
            align-items: center;
        }}

        .hero-box {{
            display: flex;
            align-items: center;
            gap: 16px;
        }}

        .hero-icon-wrap {{
            width: 76px;
            height: 76px;
            border-radius: 12px;
            background: var(--surface-2);
            border: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}

        .hero-icon-wrap img {{
            width: 58px;
            height: 58px;
        }}

        .hero-temp {{
            font-size: 2.5rem;
            font-weight: 700;
            line-height: 1.05;
            letter-spacing: -0.03em;
        }}

        .hero-desc {{
            font-size: 0.95rem;
            color: var(--text);
            margin-top: 4px;
        }}

        .hero-city {{
            font-size: 0.82rem;
            color: var(--muted);
            margin-top: 2px;
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px 18px;
        }}

        .stat-item {{
            display: flex;
            flex-direction: column;
            gap: 3px;
            padding: 8px 10px;
            border-radius: 8px;
            background: var(--surface-2);
            border: 1px solid rgba(255, 255, 255, 0.04);
        }}

        .stat-label {{
            font-size: 0.78rem;
            color: var(--muted);
        }}

        .stat-val {{
            font-size: 0.92rem;
            font-weight: 600;
            color: var(--text);
        }}

        .hourly-strip {{
            display: grid;
            grid-template-columns: repeat(10, minmax(76px, 1fr));
            border-top: 1px solid var(--border);
            background: var(--surface-2);
        }}

        .hour-slot {{
            padding: 12px 8px;
            text-align: center;
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 4px;
        }}

        .hour-slot:last-child {{
            border-right: none;
        }}

        .hour-time {{
            font-size: 0.78rem;
            color: var(--muted);
            font-variant-numeric: tabular-nums;
        }}

        .hour-icon {{
            width: 30px;
            height: 30px;
        }}

        .hour-temp {{
            font-size: 0.88rem;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }}

        .daily-section {{
            padding: 16px 20px;
        }}

        .daily-title {{
            margin: 0 0 10px;
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--muted);
        }}

        .day-row {{
            display: grid;
            grid-template-columns: 115px 1fr 140px 92px;
            align-items: center;
            gap: 12px;
            padding: 10px 4px;
            border-bottom: 1px solid var(--border);
            font-size: 0.9rem;
        }}

        .day-row:last-child {{
            border-bottom: none;
            padding-bottom: 2px;
        }}

        .day-date {{
            font-weight: 600;
        }}

        .day-cond {{
            display: flex;
            align-items: center;
            gap: 8px;
            min-width: 0;
        }}

        .day-cond img {{
            width: 28px;
            height: 28px;
            flex-shrink: 0;
        }}

        .day-cond span {{
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}

        .day-wind {{
            text-align: right;
            color: var(--muted);
            font-size: 0.82rem;
        }}

        .day-temps {{
            text-align: right;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }}

        .t-min {{
            color: var(--cold);
        }}

        .t-sep {{
            color: #52525b;
            margin: 0 2px;
        }}

        .t-max {{
            color: var(--hot);
        }}

        @media (max-width: 820px) {{
            .current-grid {{
                grid-template-columns: 1fr;
                gap: 16px;
            }}

            .stats-grid {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}

            .hourly-strip {{
                display: flex;
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
            }}

            .hour-slot {{
                flex: 0 0 76px;
            }}
        }}

        @media (max-width: 600px) {{
            .wrap {{
                padding: 14px 12px 32px;
            }}

            .current-grid {{
                padding: 14px;
            }}

            .daily-section {{
                padding: 14px;
            }}

            .day-row {{
                grid-template-columns: 88px 1fr auto;
                gap: 8px;
            }}

            .day-wind {{
                display: none;
            }}

            .day-cond span {{
                white-space: normal;
                line-height: 1.25;
                font-size: 0.84rem;
            }}
        }}
    </style>
</head>
<body>
    <div class="wrap">
        <div class="header">
            <h1 class="title">Dashboard</h1>
            <div class="meta">Астана · Обновлено {updated_at}</div>
        </div>

        <div class="panel">
            <div class="current-grid">
                <div class="hero-box">
                    <div class="hero-icon-wrap">
                        <img src="https://openweathermap.org/img/wn/{icon}@2x.png" alt="{description}">
                    </div>
                    <div>
                        <div class="hero-temp">{current_temp}°C</div>
                        <div class="hero-desc">{description}</div>
                        <div class="hero-city">Астана</div>
                    </div>
                </div>

                <div class="stats-grid">
                    <div class="stat-item">
                        <span class="stat-label">Ветер</span>
                        <span class="stat-val">{wind_speed} м/с</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Влажность</span>
                        <span class="stat-val">{humidity}%</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Давление</span>
                        <span class="stat-val">{pressure} мм рт. ст.</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Мин / Макс</span>
                        <span class="stat-val">{temp_min}°C / {temp_max}°C</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Ощущается как</span>
                        <span class="stat-val">{feels_like}°C</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Облачность</span>
                        <span class="stat-val">{clouds}%</span>
                    </div>
                </div>
            </div>

            <div class="hourly-strip">
                {hourly_html}
            </div>
        </div>

        <div class="panel daily-section">
            <h2 class="daily-title">Прогноз по дням</h2>
            {daily_html}
        </div>
    </div>
</body>
</html>"""

        return html_template.format(
            updated_at=updated_at,
            icon=current["icon"],
            current_temp=current["temp"],
            description=current["description"],
            wind_speed=current["wind_speed"],
            humidity=current["humidity"],
            pressure=current["pressure_mmhg"],
            temp_min=current["temp_min"],
            temp_max=current["temp_max"],
            feels_like=current["feels_like"],
            clouds=current["clouds"],
            hourly_html=hourly_html,
            daily_html=daily_html,
        )


if __name__ == "__main__":
    api_key = os.getenv("OPENWEATHER_API_KEY")
    weather = AstanaWeather(api_key=api_key)
    html_content = weather.generate_html()

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    print("HTML файл создан: index.html")
        
