import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
from fpdf import FPDF
import re
import os
from datetime import datetime

class WhatsAppAnalyzer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("WhatsApp Group Analyzer")
        self.root.geometry("500x400")
        self.root.configure(bg="#f0f2f5")

        self.df = None
        self.file_path = None

        self.create_widgets()
        self.root.mainloop()

    def create_widgets(self):
        tk.Label(self.root, text="WhatsApp Group Analyzer", font=("Helvetica", 20, "bold"), bg="#f0f2f5", fg="#4a90e2").pack(pady=20)

        btn_style = {"font": ("Helvetica", 12), "width": 30, "height": 2, "bg": "#4a90e2", "fg": "white"}

        tk.Button(self.root, text="Upload Chat File", command=self.upload_file, **btn_style).pack(pady=10)
        tk.Button(self.root, text="Generate Report", command=self.generate_report, **btn_style).pack(pady=10)

        # FIXED: Exit button with safe bg override
        exit_btn = tk.Button(self.root, text="Exit", command=self.root.quit, **btn_style)
        exit_btn.configure(bg="#e74c3c")
        exit_btn.pack(pady=20)

        self.status = tk.Label(self.root, text="No file uploaded", bg="#f0f2f5", fg="#555")
        self.status.pack(pady=10)

    def upload_file(self):
        self.file_path = filedialog.askopenfilename(filetypes=[("Text files", "*_chat.txt")])
        if self.file_path:
            self.status.config(text=f"Loaded: {os.path.basename(self.file_path)}")
            self.parse_chat()

    def parse_chat(self):
        with open(self.file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        data = []
        pattern = r'(\d{1,2}/\d{1,2}/\d{2,4}, \d{1,2}:\d{2}\s?[AP]M) - (.*?): (.*)'
        for line in lines:
            match = re.match(pattern, line)
            if match:
                date_time = match.group(1)
                author = match.group(2)
                message = match.group(3)
                data.append([date_time, author, message])

        self.df = pd.DataFrame(data, columns=['DateTime', 'Author', 'Message'])
        self.df['DateTime'] = pd.to_datetime(self.df['DateTime'], format='%d/%m/%y, %I:%M %p', errors='coerce')
        self.df.dropna(subset=['DateTime'], inplace=True)
        self.df['Date'] = self.df['DateTime'].dt.date
        self.df['Time'] = self.df['DateTime'].dt.strftime('%H:00')
        self.df['Weekday'] = self.df['DateTime'].dt.day_name()
        self.df['Emoji'] = self.df['Message'].apply(self.extract_emojis)
        messagebox.showinfo("Success", f"Parsed {len(self.df)} messages!")

    def extract_emojis(self, text):
        emoji_pattern = re.compile("[\U0001F600-\U0001F64F]")
        return ' '.join(emoji_pattern.findall(text))

    def generate_report(self):
        if self.df is None:
            messagebox.showerror("Error", "Upload a chat first!")
            return

        report_dir = "WhatsApp_Report"
        os.makedirs(report_dir, exist_ok=True)

        # 1. Top Talkers
        top_talkers = self.df['Author'].value_counts().head(10)
        plt.figure(figsize=(10, 6))
        sns.barplot(x=top_talkers.values, y=top_talkers.index, palette="viridis")
        plt.title("Top 10 Talkers")
        plt.xlabel("Messages")
        plt.tight_layout()
        plt.savefig(f"{report_dir}/top_talkers.png")
        plt.close()

        # 2. Peak Hours Heatmap
        hourly = self.df.groupby(['Weekday', 'Time']).size().unstack(fill_value=0)
        weekday_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        hourly = hourly.reindex(weekday_order)
        plt.figure(figsize=(12, 6))
        sns.heatmap(hourly, cmap="YlGnBu", annot=True, fmt="d")
        plt.title("Messages by Hour & Day")
        plt.tight_layout()
        plt.savefig(f"{report_dir}/heatmap.png")
        plt.close()

        # 3. Word Cloud
        text = ' '.join(self.df['Message'])
        wordcloud = WordCloud(width=800, height=400, background_color='white').generate(text)
        wordcloud.to_file(f"{report_dir}/wordcloud.png")

        # 4. Emoji Cloud
        emojis = ' '.join(self.df['Emoji'])
        if emojis.strip():
            emoji_cloud = WordCloud(width=800, height=400, background_color='white').generate(emojis)
            emoji_cloud.to_file(f"{report_dir}/emojis.png")

        # 5. PDF Report
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "WhatsApp Group Analysis", ln=1, align='C')
        pdf.ln(10)
        pdf.set_font("Arial", size=12)
        pdf.cell(0, 10, f"Total Messages: {len(self.df)}", ln=1)
        pdf.cell(0, 10, f"Participants: {self.df['Author'].nunique()}", ln=1)
        pdf.cell(0, 10, f"Date Range: {self.df['Date'].min()} to {self.df['Date'].max()}", ln=1)
        pdf.ln(10)

        images = ["top_talkers.png", "heatmap.png", "wordcloud.png"]
        if emojis.strip():
            images.append("emojis.png")

        for img in images:
            img_path = f"{report_dir}/{img}"
            if os.path.exists(img_path):
                pdf.add_page()
                pdf.image(img_path, x=10, y=10, w=190)

        pdf_file = f"{report_dir}/WhatsApp_Report.pdf"
        pdf.output(pdf_file)

        messagebox.showinfo("Done!", f"Report saved to:\n{report_dir}\nOpen WhatsApp_Report.pdf")

# ============== RUN APP ==============
if __name__ == "__main__":
    WhatsAppAnalyzer()