import customtkinter as ctk
from google import genai
from google.genai import types
import anthropic
import threading
import json
import os
from datetime import datetime
from tkinter import filedialog

_config_fajl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
with open(_config_fajl, "r") as _f:
    _config = json.load(_f)
GEMINI_API_KEY = _config["gemini_api_key"]
CLAUDE_API_KEY = _config["claude_api_key"]
BESZELGETESEK_MAPPA = os.path.expanduser("~/ClaudeGeminiChat/beszelgetesek")
BEALLITASOK_FAJL = os.path.expanduser("~/ClaudeGeminiChat/beallitasok.json")
os.makedirs(BESZELGETESEK_MAPPA, exist_ok=True)

gemini_client = genai.Client(api_key=GEMINI_API_KEY)
claude_client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)

aktiv_ai = "claude"

# ── Beállítások ─────────────────────────────────────────────────

def beallitasok_betolt():
    if os.path.exists(BEALLITASOK_FAJL):
        with open(BEALLITASOK_FAJL, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"rolam": "", "stilus": "Mindig tegezz. Légy közvetlen, okos és természetes. Kerüld a formális stílust."}

def beallitasok_ment(adatok):
    with open(BEALLITASOK_FAJL, "w", encoding="utf-8") as f:
        json.dump(adatok, f, ensure_ascii=False, indent=2)

def rendszeruzenet_osszeallit():
    reszek = []
    if beallitasok.get("rolam"):
        reszek.append(f"Információk a felhasználóról:\n{beallitasok['rolam']}")
    if beallitasok.get("stilus"):
        reszek.append(f"Kommunikációs stílus:\n{beallitasok['stilus']}")
    return "\n\n".join(reszek) if reszek else None

# ── Fájl műveletek ──────────────────────────────────────────────

def beszelgetesek_listaja():
    return sorted([f for f in os.listdir(BESZELGETESEK_MAPPA) if f.endswith(".json")], reverse=True)

def beszelgetes_betolt(fajlnev):
    with open(os.path.join(BESZELGETESEK_MAPPA, fajlnev), "r", encoding="utf-8") as f:
        return json.load(f)

def beszelgetes_ment(fajlnev, adatok):
    with open(os.path.join(BESZELGETESEK_MAPPA, fajlnev), "w", encoding="utf-8") as f:
        json.dump(adatok, f, ensure_ascii=False, indent=2)

def uj_fajlnev():
    return datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"

# ── App állapot ─────────────────────────────────────────────────

beallitasok = beallitasok_betolt()
aktualis_fajl = None
aktualis_historia = []
aktualis_chat = None
internet_be = True
feltoltott_fajlok = []

# ── UI ─────────────────────────────────────────────────────────

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("ClaudeGemini Chat")
app.geometry("950x720")
app.resizable(True, True)

main_frame = ctk.CTkFrame(app, fg_color="transparent")
main_frame.pack(fill="both", expand=True, padx=10, pady=10)

# ── Bal oldalsáv ────────────────────────────────────────────────

sidebar = ctk.CTkFrame(main_frame, width=250, corner_radius=12)
sidebar.pack(side="left", fill="y", padx=(0, 10))
sidebar.pack_propagate(False)

ctk.CTkLabel(sidebar, text="💬 Beszélgetések", font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(15, 10), padx=10)

uj_btn = ctk.CTkButton(sidebar, text="+ Új beszélgetés", height=38,
                        font=ctk.CTkFont(size=13, weight="bold"),
                        fg_color="#2563eb", hover_color="#1d4ed8")
uj_btn.pack(padx=10, pady=(0, 6), fill="x")

beallitas_btn = ctk.CTkButton(sidebar, text="⚙️ Beállítások", height=34,
                               font=ctk.CTkFont(size=13),
                               fg_color="#374151", hover_color="#1f2937")
beallitas_btn.pack(padx=10, pady=(0, 8), fill="x")

# AI kapcsoló
ai_keret = ctk.CTkFrame(sidebar, fg_color="#1f2937", corner_radius=8)
ai_keret.pack(padx=10, pady=(0, 6), fill="x")

ai_cimke = ctk.CTkLabel(ai_keret, text="🤖 Claude",
                         font=ctk.CTkFont(size=12, weight="bold"), text_color="#a78bfa")
ai_cimke.pack(side="left", padx=10, pady=8)

ai_toggle = ctk.CTkButton(ai_keret, text="●", width=36, height=28,
                           fg_color="#7c3aed", hover_color="#6d28d9",
                           font=ctk.CTkFont(size=16))
ai_toggle.pack(side="right", padx=8, pady=6)

# Internet kapcsoló
internet_keret = ctk.CTkFrame(sidebar, fg_color="#1f2937", corner_radius=8)
internet_keret.pack(padx=10, pady=(0, 10), fill="x")

internet_cimke = ctk.CTkLabel(internet_keret, text="🌐 Internet: BE",
                               font=ctk.CTkFont(size=12, weight="bold"), text_color="#4ade80")
internet_cimke.pack(side="left", padx=10, pady=8)

internet_toggle = ctk.CTkButton(internet_keret, text="●", width=36, height=28,
                                 fg_color="#16a34a", hover_color="#15803d",
                                 font=ctk.CTkFont(size=16))
internet_toggle.pack(side="right", padx=8, pady=6)

lista_keret = ctk.CTkScrollableFrame(sidebar, fg_color="transparent")
lista_keret.pack(fill="both", expand=True, padx=5)

# ── Jobb oldali chat terület ────────────────────────────────────

chat_keret = ctk.CTkFrame(main_frame, corner_radius=12)
chat_keret.pack(side="left", fill="both", expand=True)

chat_cim = ctk.CTkLabel(chat_keret, text="✨ ClaudeGemini Chat", font=ctk.CTkFont(size=20, weight="bold"))
chat_cim.pack(pady=(15, 10))

chat_box = ctk.CTkTextbox(chat_keret, font=ctk.CTkFont(size=14), wrap="word", state="disabled")
chat_box.pack(fill="both", expand=True, padx=15, pady=(0, 6))

fajl_chip_keret = ctk.CTkFrame(chat_keret, fg_color="transparent")

input_frame = ctk.CTkFrame(chat_keret, fg_color="transparent")
input_frame.pack(padx=15, pady=(0, 15), fill="x")

fajl_btn = ctk.CTkButton(input_frame, text="📎", width=45, height=45,
                          font=ctk.CTkFont(size=20),
                          fg_color="#374151", hover_color="#1f2937")
fajl_btn.pack(side="left", padx=(0, 8))

input_field = ctk.CTkEntry(input_frame, placeholder_text="Írj egy üzenetet...",
                            font=ctk.CTkFont(size=14), height=45)
input_field.pack(side="left", fill="x", expand=True, padx=(0, 8))

send_btn = ctk.CTkButton(input_frame, text="Küldés", width=100, height=45,
                          font=ctk.CTkFont(size=14, weight="bold"))
send_btn.pack(side="right")

# ── Funkciók ────────────────────────────────────────────────────

def ai_nev():
    return "Claude" if aktiv_ai == "claude" else "Gemini"

def markdown_tisztit(szoveg):
    import re
    szoveg = re.sub(r'\*\*(.+?)\*\*', r'\1', szoveg)
    szoveg = re.sub(r'\*(.+?)\*', r'\1', szoveg)
    szoveg = re.sub(r'__(.+?)__', r'\1', szoveg)
    szoveg = re.sub(r'_(.+?)_', r'\1', szoveg)
    return szoveg

def uzenet_hozzaad(ki, szoveg):
    chat_box.configure(state="normal")
    chat_box.insert("end", f"{ki}: {markdown_tisztit(szoveg)}\n\n")
    chat_box.see("end")
    chat_box.configure(state="disabled")

def chip_frissit():
    for w in fajl_chip_keret.winfo_children():
        w.destroy()
    if not feltoltott_fajlok:
        fajl_chip_keret.pack_forget()
        return
    fajl_chip_keret.pack(padx=15, pady=(0, 4), fill="x", before=input_frame)
    for i, fajl in enumerate(feltoltott_fajlok):
        ikon = "📄" if fajl["tipus"] == "pdf" else "🖼️"
        chip = ctk.CTkFrame(fajl_chip_keret, fg_color="#1e3a5f", corner_radius=8)
        chip.pack(side="left", padx=(0, 6), pady=4)
        ctk.CTkLabel(chip, text=f"{ikon} {fajl['nev'][:25]}",
                     font=ctk.CTkFont(size=12)).pack(side="left", padx=(8, 4), pady=6)
        ctk.CTkButton(chip, text="✕", width=24, height=24, font=ctk.CTkFont(size=11),
                      fg_color="transparent", hover_color="#7f1d1d",
                      command=lambda idx=i: fajl_torol(idx)).pack(side="right", padx=(0, 4))

def fajl_torol(idx):
    global feltoltott_fajlok
    if 0 <= idx < len(feltoltott_fajlok):
        nev = feltoltott_fajlok[idx]["nev"]
        feltoltott_fajlok.pop(idx)
        chip_frissit()
        uzenet_hozzaad("ℹ️", f"Eltávolítva: {nev}")

def fajl_hozzaad():
    utvonal = filedialog.askopenfilename(
        title="Fájl kiválasztása",
        filetypes=[("Támogatott fájlok", "*.pdf *.png *.jpg *.jpeg *.webp *.heic"),
                   ("PDF", "*.pdf"), ("Képek", "*.png *.jpg *.jpeg *.webp *.heic")]
    )
    if not utvonal:
        return
    if len(feltoltott_fajlok) >= 5:
        uzenet_hozzaad("ℹ️", "Maximum 5 fájl tölthető fel egyszerre.")
        return
    import unicodedata
    nev = unicodedata.normalize('NFC', os.path.basename(utvonal))
    utvonal_nfc = unicodedata.normalize('NFC', utvonal)
    tipus = "pdf" if utvonal_nfc.lower().endswith(".pdf") else "kep"
    uzenet_hozzaad("ℹ️", f"⏳ Feltöltés: {nev}...")
    fajl_btn.configure(state="disabled")

    def feltolt():
        import tempfile, shutil
        kiterjesztes = os.path.splitext(utvonal_nfc)[1].lower()
        try:
            with tempfile.NamedTemporaryFile(suffix=kiterjesztes, delete=False) as tmp:
                tmp_utvonal = tmp.name
            shutil.copy2(utvonal_nfc, tmp_utvonal)
            obj = gemini_client.files.upload(file=tmp_utvonal)
            os.unlink(tmp_utvonal)
            feltoltott_fajlok.append({"nev": nev, "obj": obj, "tipus": tipus})
            app.after(0, chip_frissit)
            app.after(0, lambda: uzenet_hozzaad("ℹ️", f"✅ Kész: {nev}"))
        except Exception as e:
            app.after(0, lambda err=str(e): uzenet_hozzaad("Hiba", err))
        finally:
            app.after(0, lambda: fajl_btn.configure(state="normal"))

    threading.Thread(target=feltolt, daemon=True).start()

def fajlok_torlese():
    global feltoltott_fajlok
    feltoltott_fajlok = []
    chip_frissit()

def uj_chat_letrehoz(historia=[]):
    rendszer = rendszeruzenet_osszeallit()
    if aktiv_ai == "claude":
        return {"tipus": "claude", "historia": list(historia), "rendszer": rendszer or ""}
    else:
        genai_historia = [
            types.Content(role=u["role"], parts=[types.Part(text=u["text"])])
            for u in historia
        ]
        eszkozok = [types.Tool(google_search=types.GoogleSearch())] if internet_be else []
        chat = gemini_client.chats.create(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=rendszer,
                temperature=0.2,
                tools=eszkozok if eszkozok else None
            ),
            history=genai_historia
        )
        return {"tipus": "gemini", "chat": chat}

def uzenet_kuldes_ai(chat_obj, szoveg, fajlok=[]):
    if chat_obj["tipus"] == "claude":
        historia = chat_obj["historia"].copy()
        historia.append({"role": "user", "text": szoveg})
        claude_historia = [
            {"role": "user" if u["role"] == "user" else "assistant", "content": u["text"]}
            for u in historia
        ]
        valasz = claude_client.messages.create(
            model="claude-opus-4-6",
            max_tokens=2048,
            system=chat_obj["rendszer"],
            messages=claude_historia
        )
        valasz_szoveg = valasz.content[0].text
        chat_obj["historia"].append({"role": "user", "text": szoveg})
        chat_obj["historia"].append({"role": "model", "text": valasz_szoveg})
        return valasz_szoveg
    else:
        if fajlok:
            tartalom = [f["obj"] for f in fajlok] + [szoveg]
            valasz = chat_obj["chat"].send_message(tartalom)
        else:
            valasz = chat_obj["chat"].send_message(szoveg)
        return valasz.text

def ai_kapcsolo():
    global aktiv_ai, aktualis_chat
    aktiv_ai = "gemini" if aktiv_ai == "claude" else "claude"
    if aktiv_ai == "claude":
        ai_cimke.configure(text="🤖 Claude", text_color="#a78bfa")
        ai_toggle.configure(fg_color="#7c3aed", hover_color="#6d28d9")
    else:
        ai_cimke.configure(text="🤖 Gemini", text_color="#4ade80")
        ai_toggle.configure(fg_color="#16a34a", hover_color="#15803d")
    aktualis_chat = uj_chat_letrehoz(aktualis_historia)

def internet_kapcsolo():
    global internet_be, aktualis_chat
    internet_be = not internet_be
    if internet_be:
        internet_cimke.configure(text="🌐 Internet: BE", text_color="#4ade80")
        internet_toggle.configure(fg_color="#16a34a", hover_color="#15803d")
    else:
        internet_cimke.configure(text="🌐 Internet: KI", text_color="#9ca3af")
        internet_toggle.configure(fg_color="#4b5563", hover_color="#374151")
    if aktualis_chat:
        aktualis_chat = uj_chat_letrehoz(aktualis_historia)

def lista_frissit():
    for w in lista_keret.winfo_children():
        w.destroy()
    fajlok = beszelgetesek_listaja()
    if not fajlok:
        ctk.CTkLabel(lista_keret, text="Nincs még beszélgetés",
                     text_color="gray", font=ctk.CTkFont(size=12)).pack(pady=20)
        return
    for fajl in fajlok:
        try:
            adat = beszelgetes_betolt(fajl)
            cim = adat.get("cim", "Névtelen")
            datum = adat.get("datum", "")[:10]
            ai = adat.get("ai", "")
            ikon = "🟣" if ai == "claude" else "🟢"
            sor = ctk.CTkFrame(lista_keret, fg_color="transparent")
            sor.pack(fill="x", pady=2)
            szin = "#2563eb" if fajl == aktualis_fajl else "transparent"
            ctk.CTkButton(sor, text="🗑", width=28, height=55,
                          fg_color="transparent", hover_color="#7f1d1d",
                          command=lambda f=fajl: beszelgetes_torol(f)).pack(side="right")
            ctk.CTkButton(sor, text="✎", width=28, height=55,
                          fg_color="transparent", hover_color="#1e3a5f",
                          font=ctk.CTkFont(size=16),
                          command=lambda f=fajl: beszelgetes_atnevez(f)).pack(side="right")
            ctk.CTkButton(sor, text=f"{ikon} {cim}\n{datum}", height=55, anchor="w",
                          font=ctk.CTkFont(size=12), fg_color=szin, hover_color="#1e3a5f",
                          command=lambda f=fajl: beszelgetes_megnyit(f)).pack(side="left", fill="x", expand=True)
        except:
            pass

def beszelgetes_megnyit(fajlnev):
    global aktualis_fajl, aktualis_historia, aktualis_chat
    fajlok_torlese()
    aktualis_fajl = fajlnev
    adat = beszelgetes_betolt(fajlnev)
    aktualis_historia = adat.get("uzenetek", [])
    aktualis_chat = uj_chat_letrehoz(aktualis_historia)
    chat_box.configure(state="normal")
    chat_box.delete("1.0", "end")
    chat_box.configure(state="disabled")
    chat_cim.configure(text=adat.get("cim", "Beszélgetés"))
    for u in aktualis_historia:
        uzenet_hozzaad("Te" if u["role"] == "user" else u.get("ai", ai_nev()), u["text"])
    lista_frissit()

def uj_beszelgetes():
    global aktualis_fajl, aktualis_historia, aktualis_chat
    fajlok_torlese()
    aktualis_fajl = uj_fajlnev()
    aktualis_historia = []
    aktualis_chat = uj_chat_letrehoz()
    chat_box.configure(state="normal")
    chat_box.delete("1.0", "end")
    chat_box.configure(state="disabled")
    chat_cim.configure(text="✨ Új beszélgetés")
    uzenet_hozzaad(ai_nev(), "Szia! Miben segíthetek?")
    lista_frissit()
    input_field.focus()

def beszelgetes_atnevez(fajlnev):
    adat = beszelgetes_betolt(fajlnev)
    regi_cim = adat.get("cim", "")
    ablak = ctk.CTkToplevel(app)
    ablak.title("Átnevezés")
    ablak.geometry("400x150")
    ablak.grab_set()
    ctk.CTkLabel(ablak, text="Új név:", font=ctk.CTkFont(size=14)).pack(pady=(20, 5))
    nev_mezo = ctk.CTkEntry(ablak, font=ctk.CTkFont(size=13), width=340)
    nev_mezo.pack(padx=20)
    nev_mezo.insert(0, regi_cim)
    nev_mezo.select_range(0, "end")
    nev_mezo.focus()

    def ment(e=None):
        uj_cim = nev_mezo.get().strip()
        if uj_cim:
            adat["cim"] = uj_cim
            beszelgetes_ment(fajlnev, adat)
            if aktualis_fajl == fajlnev:
                chat_cim.configure(text=uj_cim)
            lista_frissit()
        ablak.destroy()

    nev_mezo.bind("<Return>", ment)
    ctk.CTkButton(ablak, text="Mentés", command=ment, width=120).pack(pady=15)

def beszelgetes_torol(fajlnev):
    global aktualis_fajl
    utvonal = os.path.join(BESZELGETESEK_MAPPA, fajlnev)
    if os.path.exists(utvonal):
        os.remove(utvonal)
    if aktualis_fajl == fajlnev:
        uj_beszelgetes()
    else:
        lista_frissit()

def beallitasok_megnyit():
    ablak = ctk.CTkToplevel(app)
    ablak.title("Beállítások")
    ablak.geometry("600x600")
    ablak.grab_set()
    ctk.CTkLabel(ablak, text="⚙️ Beállítások", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 5))
    ctk.CTkLabel(ablak, text="Mindkét AI figyelembe veszi ezeket a beállításokat.",
                 text_color="gray", font=ctk.CTkFont(size=12)).pack(pady=(0, 15))
    ctk.CTkLabel(ablak, text="Rólam", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(fill="x", padx=20)
    ctk.CTkLabel(ablak, text="Név, foglalkozás, érdeklődési körök, egyéb infók",
                 text_color="gray", font=ctk.CTkFont(size=12), anchor="w").pack(fill="x", padx=20)
    rolam_mezo = ctk.CTkTextbox(ablak, height=150, font=ctk.CTkFont(size=13))
    rolam_mezo.pack(fill="x", padx=20, pady=(5, 15))
    rolam_mezo.insert("1.0", beallitasok.get("rolam", ""))
    ctk.CTkLabel(ablak, text="Kommunikációs stílus", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(fill="x", padx=20)
    ctk.CTkLabel(ablak, text="Hogyan kommunikáljon veled az AI?",
                 text_color="gray", font=ctk.CTkFont(size=12), anchor="w").pack(fill="x", padx=20)
    stilus_mezo = ctk.CTkTextbox(ablak, height=120, font=ctk.CTkFont(size=13))
    stilus_mezo.pack(fill="x", padx=20, pady=(5, 20))
    stilus_mezo.insert("1.0", beallitasok.get("stilus", ""))

    def ment():
        beallitasok["rolam"] = rolam_mezo.get("1.0", "end").strip()
        beallitasok["stilus"] = stilus_mezo.get("1.0", "end").strip()
        beallitasok_ment(beallitasok)
        ablak.destroy()

    ctk.CTkButton(ablak, text="💾 Mentés", height=40,
                  font=ctk.CTkFont(size=14, weight="bold"), command=ment).pack(padx=20, fill="x")

def kuldes():
    kerdes = input_field.get().strip()
    if not kerdes or aktualis_chat is None:
        return
    input_field.delete(0, "end")
    send_btn.configure(state="disabled", text="...")
    uzenet_hozzaad("Te", kerdes)
    aktualis_historia.append({"role": "user", "text": kerdes, "datum": datetime.now().isoformat()})

    def valasz_ker():
        try:
            valasz_szoveg = uzenet_kuldes_ai(aktualis_chat, kerdes, feltoltott_fajlok)
            cim = kerdes[:40] + ("…" if len(kerdes) > 40 else "")
            aktualis_historia.append({"role": "model", "text": valasz_szoveg,
                                      "ai": ai_nev(), "datum": datetime.now().isoformat()})
            beszelgetes_ment(aktualis_fajl, {
                "cim": cim,
                "datum": datetime.now().isoformat(),
                "ai": aktiv_ai,
                "uzenetek": aktualis_historia
            })

            def ui_frissit():
                uzenet_hozzaad(ai_nev(), valasz_szoveg)
                chat_cim.configure(text=cim)
                lista_frissit()
            app.after(0, ui_frissit)
        except Exception as e:
            app.after(0, lambda err=str(e): uzenet_hozzaad("Hiba", err))
        finally:
            app.after(0, lambda: send_btn.configure(state="normal", text="Küldés"))

    threading.Thread(target=valasz_ker, daemon=True).start()

# ── Összekötés ──────────────────────────────────────────────────

send_btn.configure(command=kuldes)
input_field.bind("<Return>", lambda e: kuldes())
uj_btn.configure(command=uj_beszelgetes)
beallitas_btn.configure(command=beallitasok_megnyit)
fajl_btn.configure(command=fajl_hozzaad)
internet_toggle.configure(command=internet_kapcsolo)
ai_toggle.configure(command=ai_kapcsolo)

# ── Indítás ─────────────────────────────────────────────────────

fajlok = beszelgetesek_listaja()
if fajlok:
    beszelgetes_megnyit(fajlok[0])
else:
    uj_beszelgetes()

lista_frissit()
app.mainloop()
