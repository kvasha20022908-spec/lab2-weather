#!/usr/bin/env python3
import json
import xml.etree.ElementTree as ET
import requests
import sys
import os
from datetime import datetime

# Кроссплатформенная настройка кодировки
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# API-ключ OpenWeatherMap
API_KEY = "0ad3cb0a22391abd9e9f7436a803cbbf"
BASE_URL = "https://api.openweathermap.org/data/2.5/forecast"

def get_forecast(city):
    """Получает 5-дневный прогноз для города."""
    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric",
        "lang": "ru"
    }
    
    try:
        print(f"[INFO] Запрос к OpenWeatherMap API для города: {city}")
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        print(f"[SUCCESS] Получен прогноз на 5 дней")
        return data
    except requests.exceptions.Timeout:
        print("[ERROR] Превышено время ожидания")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            print("[ERROR] Неверный API-ключ. Проверьте API_KEY в коде.")
        elif response.status_code == 404:
            print(f"[ERROR] Город '{city}' не найден.")
        else:
            print(f"[ERROR] Ошибка HTTP: {e}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Ошибка запроса: {e}")
        sys.exit(1)

def parse_daily_forecast(data):
    """Извлекает мин/макс температуру на каждый день."""
    daily = {}
    
    for item in data["list"]:
        date_str = item["dt_txt"].split()[0]
        temp = item["main"]["temp"]
        weather_desc = item["weather"][0]["description"]
        wind = item["wind"]["speed"]
        
        if date_str not in daily:
            daily[date_str] = {
                "date": date_str,
                "min_temp": temp,
                "max_temp": temp,
                "descriptions": [],
                "wind_speeds": []
            }
        
        if temp < daily[date_str]["min_temp"]:
            daily[date_str]["min_temp"] = temp
        if temp > daily[date_str]["max_temp"]:
            daily[date_str]["max_temp"] = temp
        
        daily[date_str]["descriptions"].append(weather_desc)
        daily[date_str]["wind_speeds"].append(wind)
    
    result = []
    for date_str in sorted(daily.keys()):
        day = daily[date_str]
        most_common_desc = max(set(day["descriptions"]), key=day["descriptions"].count)
        avg_wind = sum(day["wind_speeds"]) / len(day["wind_speeds"])
        
        result.append({
            "date": day["date"],
            "min_temp": round(day["min_temp"], 1),
            "max_temp": round(day["max_temp"], 1),
            "description": most_common_desc,
            "wind_avg": round(avg_wind, 1)
        })
    
    return result

def save_to_json(forecast, city, filename="weather_forecast.json"):
    """Сохраняет прогноз в JSON."""
    output = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "city": city,
            "days": len(forecast),
            "source": "OpenWeatherMap API"
        },
        "forecast": forecast
    }
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    file_size = os.path.getsize(filename)
    print(f"[SUCCESS] Данные сохранены в JSON: {filename} ({file_size} байт)")

def save_to_xml(forecast, city, filename="weather_forecast.xml"):
    """Сохраняет прогноз в XML."""
    root = ET.Element("WeatherForecast")
    
    metadata = ET.SubElement(root, "Metadata")
    ET.SubElement(metadata, "GeneratedAt").text = datetime.now().isoformat()
    ET.SubElement(metadata, "City").text = city
    ET.SubElement(metadata, "Days").text = str(len(forecast))
    ET.SubElement(metadata, "Source").text = "OpenWeatherMap API"
    
    days_elem = ET.SubElement(root, "Days")
    for day in forecast:
        day_elem = ET.SubElement(days_elem, "Day")
        ET.SubElement(day_elem, "Date").text = day["date"]
        ET.SubElement(day_elem, "MinTemp").text = str(day["min_temp"])
        ET.SubElement(day_elem, "MaxTemp").text = str(day["max_temp"])
        ET.SubElement(day_elem, "Description").text = day["description"]
        ET.SubElement(day_elem, "WindAvg").text = str(day["wind_avg"])
    
    tree = ET.ElementTree(root)
    tree.write(filename, encoding="utf-8", xml_declaration=True)
    
    file_size = os.path.getsize(filename)
    print(f"[SUCCESS] Данные сохранены в XML: {filename} ({file_size} байт)")

def main():
    print("=" * 50)
    print("ПРОГНОЗ ПОГОДЫ НА 5 ДНЕЙ")
    print("OpenWeatherMap API")
    print("=" * 50)
    
    if len(sys.argv) > 1:
        city = " ".join(sys.argv[1:])
    else:
        city = input("Введите название города: ").strip()
    
    if not city:
        print("[ERROR] Название города не может быть пустым")
        sys.exit(1)
    
    print(f"\n[INFO] Загрузка прогноза для: {city}\n")
    
    data = get_forecast(city)
    forecast = parse_daily_forecast(data)
    
    if not forecast:
        print("[WARNING] Нет данных для отображения")
        sys.exit(0)
    
    print(f"{'─' * 60}")
    print(f"Прогноз на {len(forecast)} дней для города: {city}")
    print(f"{'─' * 60}")
    print(f"{'Дата':<12} {'Мин':<8} {'Макс':<8} {'Описание':<20} {'Ветер':<8}")
    print(f"{'─' * 60}")
    
    for day in forecast:
        print(f"{day['date']:<12} {day['min_temp']:<8} {day['max_temp']:<8} {day['description']:<20} {day['wind_avg']:<8} м/с")
    
    print(f"{'─' * 60}\n")
    
    save_to_json(forecast, city)
    save_to_xml(forecast, city)
    
    print("\nГотово!")

if __name__ == "__main__":
    main()