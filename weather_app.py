import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import threading
import time
from datetime import datetime, timedelta
from collections import OrderedDict

class WeatherCache:
    def __init__(self, expire_minutes=30):
        self.cache = OrderedDict()
        self.expire_minutes = expire_minutes
    
    def get(self, city):
        city_lower = city.lower()
        if city_lower in self.cache:
            data, timestamp = self.cache[city_lower]
            if datetime.now() - timestamp < timedelta(minutes=self.expire_minutes):
                return data
            else:
                del self.cache[city_lower]
        return None
    
    def set(self, city, data):
        self.cache[city.lower()] = (data, datetime.now())
        if len(self.cache) > 50:
            self.cache.popitem(last=False)
    
    def clear(self):
        self.cache.clear()

class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("天气查询工具")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        self.cache = WeatherCache()
        self.history = []
        self.max_history = 20
        
        self.create_widgets()
        self.load_history()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        input_frame = ttk.LabelFrame(main_frame, text="城市查询", padding="10")
        input_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(input_frame, text="城市名称:").grid(row=0, column=0, padx=5, pady=5)
        
        self.city_var = tk.StringVar()
        self.city_entry = ttk.Entry(input_frame, textvariable=self.city_var, width=30)
        self.city_entry.grid(row=0, column=1, padx=5, pady=5)
        self.city_var.trace("w", self.on_city_input)
        
        self.search_button = ttk.Button(input_frame, text="查询天气", command=self.search_weather)
        self.search_button.grid(row=0, column=2, padx=5, pady=5)
        
        self.multi_city_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(input_frame, text="多城市查询(用逗号分隔)", variable=self.multi_city_var).grid(row=0, column=3, padx=5, pady=5)
        
        self.clear_cache_button = ttk.Button(input_frame, text="清除缓存", command=self.clear_cache)
        self.clear_cache_button.grid(row=0, column=4, padx=5, pady=5)
        
        history_frame = ttk.LabelFrame(main_frame, text="历史查询", padding="10")
        history_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(history_frame, text="历史记录:").pack(side=tk.LEFT, padx=5)
        
        self.history_var = tk.StringVar()
        self.history_combo = ttk.Combobox(history_frame, textvariable=self.history_var, width=30, state="readonly")
        self.history_combo.pack(side=tk.LEFT, padx=5)
        self.history_combo.bind("<<ComboboxSelected>>", self.on_history_select)
        
        self.clear_history_button = ttk.Button(history_frame, text="清除历史", command=self.clear_history)
        self.clear_history_button.pack(side=tk.LEFT, padx=5)
        
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.current_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.current_tab, text="当前天气")
        
        self.forecast_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.forecast_tab, text="7天预报")
        
        self.create_current_tab()
        self.create_forecast_tab()
        
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def create_current_tab(self):
        canvas = tk.Canvas(self.current_tab)
        scrollbar = ttk.Scrollbar(self.current_tab, orient="vertical", command=canvas.yview)
        self.current_content = ttk.Frame(canvas)
        
        self.current_content.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.current_content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_forecast_tab(self):
        columns = ("date", "weather", "high_temp", "low_temp", "wind", "rain_chance")
        self.forecast_tree = ttk.Treeview(self.forecast_tab, columns=columns, show="headings", height=20)
        
        self.forecast_tree.heading("date", text="日期")
        self.forecast_tree.heading("weather", text="天气")
        self.forecast_tree.heading("high_temp", text="最高温(°C)")
        self.forecast_tree.heading("low_temp", text="最低温(°C)")
        self.forecast_tree.heading("wind", text="风向")
        self.forecast_tree.heading("rain_chance", text="降水概率")
        
        self.forecast_tree.column("date", width=100)
        self.forecast_tree.column("weather", width=150)
        self.forecast_tree.column("high_temp", width=80)
        self.forecast_tree.column("low_temp", width=80)
        self.forecast_tree.column("wind", width=150)
        self.forecast_tree.column("rain_chance", width=100)
        
        scrollbar = ttk.Scrollbar(self.forecast_tab, orient="vertical", command=self.forecast_tree.yview)
        self.forecast_tree.configure(yscrollcommand=scrollbar.set)
        
        self.forecast_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def on_city_input(self, *args):
        pass
    
    def on_history_select(self, event):
        selected = self.history_var.get()
        if selected:
            self.city_var.set(selected)
    
    def search_weather(self):
        cities_input = self.city_var.get().strip()
        if not cities_input:
            messagebox.showwarning("提示", "请输入城市名称")
            return
        
        if self.multi_city_var.get():
            cities = [city.strip() for city in cities_input.split(",") if city.strip()]
            if not cities:
                messagebox.showwarning("提示", "请输入有效的城市名称")
                return
        else:
            cities = [cities_input]
        
        self.search_button.config(state="disabled")
        self.status_var.set("正在查询天气...")
        
        for widget in self.current_content.winfo_children():
            widget.destroy()
        
        for item in self.forecast_tree.get_children():
            self.forecast_tree.delete(item)
        
        thread = threading.Thread(target=self.fetch_weather_thread, args=(cities,))
        thread.daemon = True
        thread.start()
    
    def fetch_weather_thread(self, cities):
        results = []
        for city in cities:
            cached_data = self.cache.get(city)
            if cached_data:
                results.append((city, cached_data, True))
                self.update_status(f"使用缓存: {city}")
            else:
                try:
                    self.update_status(f"正在查询: {city}")
                    url = f"https://wttr.in/{city}?format=j1"
                    response = requests.get(url, timeout=15)
                    response.raise_for_status()
                    data = response.json()
                    
                    if "error" in data:
                        results.append((city, {"error": "城市未找到"}, False))
                    else:
                        self.cache.set(city, data)
                        results.append((city, data, False))
                except requests.exceptions.RequestException as e:
                    results.append((city, {"error": f"请求失败: {str(e)}"}, False))
                except json.JSONDecodeError:
                    results.append((city, {"error": "数据解析失败"}, False))
                
                time.sleep(0.5)
        
        self.root.after(0, self.display_results, results)
        
        for city in cities:
            self.add_to_history(city)
    
    def update_status(self, message):
        self.root.after(0, lambda: self.status_var.set(message))
    
    def display_results(self, results):
        self.search_button.config(state="normal")
        
        all_success = False
        
        for city, data, from_cache in results:
            if "error" in data:
                self.display_error(city, data["error"])
            else:
                self.display_city_weather(city, data, from_cache)
                self.display_forecast(city, data)
                all_success = True
        
        if all_success:
            self.status_var.set("查询完成")
        else:
            self.status_var.set("查询完成，部分城市失败")
    
    def display_error(self, city, error_message):
        city_frame = ttk.LabelFrame(self.current_content, text=f"{city} - 查询失败", padding="10")
        city_frame.pack(fill=tk.X, pady=5, padx=5)
        
        error_label = ttk.Label(city_frame, text=f"错误: {error_message}", foreground="red", font=("Arial", 10))
        error_label.pack(anchor=tk.W)
    
    def display_city_weather(self, city, data, from_cache):
        cache_text = " (来自缓存)" if from_cache else ""
        city_frame = ttk.LabelFrame(self.current_content, text=f"{city} - 当前天气{cache_text}", padding="10")
        city_frame.pack(fill=tk.X, pady=5, padx=5)
        
        try:
            current = data.get("current_condition", [])[0]
            if not current:
                ttk.Label(city_frame, text="未找到天气信息", foreground="orange").pack(anchor=tk.W)
                return
            
            temp_c = current.get("temp_C", "N/A")
            temp_f = current.get("temp_F", "N/A")
            weather_desc = current.get("weatherDesc", [{}])[0].get("value", "N/A")
            humidity = current.get("humidity", "N/A")
            wind_speed = current.get("windspeedKmph", "N/A")
            wind_dir = current.get("winddir16Point", "N/A")
            feels_like = current.get("FeelsLikeC", "N/A")
            visibility = current.get("visibility", "N/A")
            pressure = current.get("pressure", "N/A")
            cloud_cover = current.get("cloudcover", "N/A")
            
            info_frame = ttk.Frame(city_frame)
            info_frame.pack(fill=tk.X, pady=5)
            
            temp_frame = ttk.LabelFrame(info_frame, text="温度信息", padding="5")
            temp_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            ttk.Label(temp_frame, text=f"当前温度: {temp_c}°C / {temp_f}°F", font=("Arial", 12, "bold")).pack(anchor=tk.W)
            ttk.Label(temp_frame, text=f"体感温度: {feels_like}°C").pack(anchor=tk.W)
            
            weather_frame = ttk.LabelFrame(info_frame, text="天气状况", padding="5")
            weather_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            ttk.Label(weather_frame, text=f"天气: {weather_desc}", font=("Arial", 11)).pack(anchor=tk.W)
            ttk.Label(weather_frame, text=f"湿度: {humidity}%").pack(anchor=tk.W)
            
            wind_frame = ttk.LabelFrame(info_frame, text="风力信息", padding="5")
            wind_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            ttk.Label(wind_frame, text=f"风速: {wind_speed} km/h").pack(anchor=tk.W)
            ttk.Label(wind_frame, text=f"风向: {wind_dir}").pack(anchor=tk.W)
            
            extra_frame = ttk.Frame(city_frame)
            extra_frame.pack(fill=tk.X, pady=5)
            
            ttk.Label(extra_frame, text=f"能见度: {visibility} km").pack(side=tk.LEFT, padx=10)
            ttk.Label(extra_frame, text=f"气压: {pressure} hPa").pack(side=tk.LEFT, padx=10)
            ttk.Label(extra_frame, text=f"云量: {cloud_cover}%").pack(side=tk.LEFT, padx=10)
            
        except (KeyError, IndexError) as e:
            ttk.Label(city_frame, text=f"数据解析错误: {str(e)}", foreground="red").pack(anchor=tk.W)
    
    def display_forecast(self, city, data):
        try:
            weather = data.get("weather", [])
            if not weather:
                return
            
            for item in self.forecast_tree.get_children():
                self.forecast_tree.delete(item)
            
            for day_data in weather[:7]:
                date = day_data.get("date", "N/A")
                max_temp = day_data.get("maxtempC", "N/A")
                min_temp = day_data.get("mintempC", "N/A")
                
                hourly = day_data.get("hourly", [{}])
                mid_day = hourly[len(hourly) // 2] if hourly else {}
                
                weather_desc = mid_day.get("weatherDesc", [{}])[0].get("value", "N/A")
                wind_speed = mid_day.get("windspeedKmph", "N/A")
                wind_dir = mid_day.get("winddir16Point", "N/A")
                rain_chance = mid_day.get("chanceofrain", "N/A")
                
                self.forecast_tree.insert("", tk.END, values=(
                    date,
                    weather_desc,
                    max_temp,
                    min_temp,
                    f"{wind_dir} {wind_speed} km/h",
                    f"{rain_chance}%"
                ))
                
        except (KeyError, IndexError) as e:
            pass
    
    def add_to_history(self, city):
        if city in self.history:
            self.history.remove(city)
        self.history.insert(0, city)
        
        if len(self.history) > self.max_history:
            self.history = self.history[:self.max_history]
        
        self.update_history_combo()
        self.save_history()
    
    def update_history_combo(self):
        self.history_combo['values'] = self.history
    
    def save_history(self):
        try:
            with open("weather_history.json", "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    
    def load_history(self):
        try:
            with open("weather_history.json", "r", encoding="utf-8") as f:
                self.history = json.load(f)
            self.update_history_combo()
        except Exception:
            self.history = []
    
    def clear_history(self):
        if messagebox.askyesno("确认", "确定要清除所有历史记录吗？"):
            self.history = []
            self.update_history_combo()
            self.save_history()
            self.status_var.set("历史记录已清除")
    
    def clear_cache(self):
        self.cache.clear()
        self.status_var.set("缓存已清除")
        messagebox.showinfo("提示", "缓存已清除")

def main():
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
