"""Uji browser (opsional): pip install playwright && playwright install chromium && python e2e_test.py"""
import subprocess, sys, time, urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = "http://localhost:8599"
shots = Path("screenshots"); shots.mkdir(exist_ok=True)
server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
                           "--server.port", "8599"], stdout=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(URL); break
        except OSError:
            time.sleep(.5)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL)
        see = lambda t: expect(page.get_by_text(t).first).to_be_visible(timeout=15000)
        gone = lambda t: expect(page.get_by_text(t)).to_have_count(0, timeout=15000)

        def fill(label, value):
            box = page.get_by_label(label, exact=True)
            box.fill(value); box.press("Tab"); page.wait_for_timeout(900)

        def shot(name):
            page.wait_for_timeout(1200)
            h = page.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
            size = page.viewport_size
            page.set_viewport_size({"width": size["width"], "height": h}); page.wait_for_timeout(500)
            page.screenshot(path=shots / f"{name}.png"); page.set_viewport_size(size)

        def choose(example):
            page.get_by_role("combobox").click()
            page.get_by_role("option", name=example).click()
            page.wait_for_timeout(1200)

        frac = lambda a, b: expect(page.locator(f'.frac[aria-label="{a}/{b}"]').first).to_be_visible(timeout=15000)
        see("x = 1"); see("y = 2"); see("Baris 2 dikurangi 3 kali baris 1"); shot("1_tunggal_2var")
        choose("Solusi banyak"); see("x = 2 − t"); see("y = t")
        choose("Tidak ada solusi"); see("Sistem tidak konsisten"); shot("2_tidak_ada_solusi")
        choose("Hasil pecahan"); frac(5, 7); frac(3, 7); gone("5/7")  # pecahan bersusun, bukan garis miring
        page.get_by_role("tab", name="Verifikasi").click(); see("Semua 2 persamaan terpenuhi"); gone("Tidak cocok"); frac(10, 7); shot("3_pecahan_verifikasi")
        page.get_by_role("tab", name="Langkah OBE").click()
        choose("Kosong"); see("x = s")
        for label, value in zip(["x (P1)", "y (P1)", "hasil (P1)", "x (P2)", "y (P2)", "hasil (P2)"],
                                ["1/2", "0,5", "3", "1", "-1", "2"]):
            fill(label, value)
        see("x = 4"); see("y = 2")  # input diketik manual
        fill("x (P1)", "abc"); see("Input belum valid")
        fill("x (P1)", "1/0"); see("penyebut tidak boleh nol")
        fill("x (P1)", "0,5"); see("x = 4"); gone("Input belum valid")
        page.get_by_role("tab", name="3 variabel").click()
        see("z = 3"); see("x = 1"); shot("4_tunggal_3var")
        choose("Solusi banyak"); see("z = t"); shot("5_banyak_3var")
        choose("Perlu tukar baris"); see("tukar baris 1 dengan baris 2")
        page.get_by_role("tab", name="4 variabel").click()
        see("w = 4"); see("z = 3"); see("y = 2"); shot("7_tunggal_4var")
        choose("Solusi banyak"); see("z = t"); see("x = 4 − t"); see("w = 1 + t"); shot("8_banyak_4var")
        choose("Tidak ada solusi"); see("Sistem tidak konsisten")
        choose("Perlu tukar baris"); see("tukar baris 1 dengan baris 2"); see("w = 4")
        page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(1000)
        tops = {round(page.get_by_label(f"{v} (P1)", exact=True).bounding_box()["y"]) for v in ["x", "y", "z", "w", "hasil"]}
        assert len(tops) == 1, f"kotak input terlipat di ponsel: {tops}"
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        shot("6_ponsel")
        assert not errors, errors
        print("E2E LULUS")
        browser.close()
finally:
    server.terminate()
