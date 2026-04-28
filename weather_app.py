import tkinter as tk
from tkinter import ttk
import requests
import json

class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("简易天气查询工具")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        self.create_widgets()
    
    def create_widgets(self):
        # 标题
        title_label = ttk.Label(self.root, text="天气查询工具", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # 城市输入区域
        input_frame = ttk.Frame(self.root)
        input_frame.pack(pady=10)
        
        city_label = ttk.Label(input_frame, text="城市名称:")
        city_label.pack(side=tk.LEFT, padx=5)
        
        self.city_entry = ttk.Entry(input_frame, width=20)
        self.city_entry.pack(side=tk.LEFT, padx=5)
        
        # 查询按钮
        search_button = ttk.Button(self.root, text="查询天气", command=self.search_weather)
        search_button.pack(pady=10)
        
        # 天气结果显示区域
        result_frame = ttk.LabelFrame(self.root, text="查询结果")
        result_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        self.result_label = ttk.Label(result_frame, text="请输入城市名称并点击查询", font=("Arial", 12))
        self.result_label.pack(pady=20)
    
    def search_weather(self):
        city = self.city_entry.get().strip()
        if not city:
            self.result_label.config(text="请输入城市名称")
            return
        
        self.result_label.config(text="正在查询天气...")
        self.root.update()
        
        weather_data = self.get_weather_data(city)
        self.display_weather(weather_data)
    
    def get_weather_data(self, city):
        try:
            url = f"https://wttr.in/{city}?format=j1"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data
        except requests.exceptions.RequestException as e:
            return {"error": f"请求失败: {str(e)}"}
        except json.JSONDecodeError:
            return {"error": "数据解析失败"}
    
    def display_weather(self, data):
        if "error" in data:
            self.result_label.config(text=data["error"])
            return
        
        try:
            current_condition = data.get("current_condition", [])[0]
            if not current_condition:
                self.result_label.config(text="未找到该城市的天气信息")
                return
            
            temp_c = current_condition.get("temp_C", "N/A")
            weather_desc = current_condition.get("weatherDesc", [{}])[0].get("value", "N/A")
            
            result_text = f"城市: {self.city_entry.get()}\n温度: {temp_c}°C\n天气: {weather_desc}"
            self.result_label.config(text=result_text)
        except (KeyError, IndexError) as e:
            self.result_label.config(text=f"数据格式错误: {str(e)}")

def main():
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
