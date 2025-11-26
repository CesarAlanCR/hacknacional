import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
import requests

DEFAULT_ENDPOINTS = {
    "Entrada": "http://localhost:8001/",
    "IA": "http://localhost:8002/",
    "Diseño": "http://localhost:8003/",
}

class SimpleInterface(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Interfaz rápida - Hackathon Polisplexity")
        self.geometry("640x420")

        # Frame de botones
        btn_frame = tk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=8, pady=8)

        for name in DEFAULT_ENDPOINTS:
            b = tk.Button(btn_frame, text=name, width=12, command=lambda n=name: self.call_service(n))
            b.pack(side=tk.LEFT, padx=6)

        # Campo para URL personalizada
        url_frame = tk.Frame(self)
        url_frame.pack(fill=tk.X, padx=8)
        tk.Label(url_frame, text="URL personalizada:").pack(side=tk.LEFT)
        self.url_entry = tk.Entry(url_frame)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(url_frame, text="GET", command=self.call_custom).pack(side=tk.LEFT)

        # Salida
        self.output = ScrolledText(self, wrap=tk.WORD, height=18)
        self.output.pack(fill=tk.BOTH, padx=8, pady=8, expand=True)

        # Footer
        footer = tk.Frame(self)
        footer.pack(fill=tk.X, padx=8, pady=(0,8))
        tk.Button(footer, text="Limpiar", command=self.clear).pack(side=tk.LEFT)
        tk.Button(footer, text="Copiar salida", command=self.copy_output).pack(side=tk.LEFT, padx=6)
        tk.Button(footer, text="Salir", command=self.quit).pack(side=tk.RIGHT)

    def log(self, text: str):
        self.output.insert(tk.END, text + "\n")
        self.output.see(tk.END)

    def call_service(self, name: str):
        url = DEFAULT_ENDPOINTS.get(name)
        if not url:
            messagebox.showerror("Error", "URL no configurada para: " + name)
            return
        self._do_get(url, name)

    def call_custom(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Introduce una URL válida")
            return
        self._do_get(url, "Personalizada")

    def _do_get(self, url: str, label: str):
        self.log(f"==> {label}: GET {url}")
        try:
            resp = requests.get(url, timeout=6)
            try:
                body = resp.json()
            except Exception:
                body = resp.text
            self.log(f"Status: {resp.status_code}")
            self.log(f"Respuesta: {body}")
        except requests.RequestException as e:
            self.log(f"ERROR: {e}")

    def clear(self):
        self.output.delete("1.0", tk.END)

    def copy_output(self):
        text = self.output.get("1.0", tk.END).strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            messagebox.showinfo("Copiado", "Salida copiada al portapapeles")
        else:
            messagebox.showinfo("Vacío", "No hay nada para copiar")

if __name__ == '__main__':
    app = SimpleInterface()
    app.mainloop()
