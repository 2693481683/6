import requests
import json

def test_weather_api():
    cities = ['Beijing', 'Shanghai']
    for city in cities:
        try:
            url = f'https://wttr.in/{city}?format=j1'
            response = requests.get(url, timeout=10)
            data = response.json()
            
            current = data.get('current_condition', [])[0]
            print(f'\n=== {city} 当前天气 ===')
            print(f'温度: {current.get("temp_C", "N/A")}°C')
            print(f'天气: {current.get("weatherDesc", [{}])[0].get("value", "N/A")}')
            print(f'湿度: {current.get("humidity", "N/A")}%')
            print(f'风速: {current.get("windspeedKmph", "N/A")} km/h')
            
            forecast = data.get('weather', [])
            print(f'\n=== {city} 未来{len(forecast)}天预报 ===')
            for i, day in enumerate(forecast[:3]):
                date = day.get('date', 'N/A')
                max_temp = day.get('maxtempC', 'N/A')
                min_temp = day.get('mintempC', 'N/A')
                
                hourly = day.get('hourly', [{}])
                mid_day = hourly[len(hourly) // 2] if hourly else {}
                rain_chance = mid_day.get('chanceofrain', 'N/A')
                weather_desc = mid_day.get('weatherDesc', [{}])[0].get('value', 'N/A')
                
                print(f'第{i+1}天 ({date}): 最高{max_temp}°C, 最低{min_temp}°C, 天气: {weather_desc}, 降水概率: {rain_chance}%')
                
        except Exception as e:
            print(f'查询{city}失败: {e}')
            import traceback
            traceback.print_exc()

    print('\n测试完成！')

if __name__ == "__main__":
    test_weather_api()
