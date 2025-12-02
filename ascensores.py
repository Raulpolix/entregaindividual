import random
from collections import defaultdict
from statistics import mean
import tkinter as tk

# =========================
#  MODELO DE SIMULACIÓN
# =========================

class Persona:
    def __init__(self, origen, destino, t_creacion):
        self.origen = origen
        self.destino = destino
        self.t_creacion = t_creacion
        self.t_subida = None
        self.t_bajada = None
        self.ascensor_asignado = None

    @property
    def tiempo_espera(self):
        if self.t_subida is None:
            return None
        return self.t_subida - self.t_creacion

    @property
    def tiempo_viaje(self):
        if self.t_bajada is None or self.t_subida is None:
            return None
        return self.t_bajada - self.t_subida


class Ascensor:
    def __init__(self, id_, piso_inicial=1, capacidad=8):
        self.id = id_
        self.piso_actual = piso_inicial
        self.capacidad = capacidad
        self.pasajeros = []
        self.objetivos = set()
        self.direccion = 0  # -1 bajando, 0 quieto, 1 subiendo

    def asignar_parada(self, piso):
        if piso != self.piso_actual:
            self.objetivos.add(piso)

    def proximo_objetivo(self):
        if not self.objetivos:
            return None
        return min(self.objetivos, key=lambda p: abs(p - self.piso_actual))

    def step(self, t, personas_esperando_por_piso):
        """
        Un paso de simulación del ascensor.
        Devuelve un diccionario con eventos para la animación.
        """
        eventos = {
            "id": self.id,
            "piso_antes": self.piso_actual,
            "piso_despues": None,
            "suben_en": [],
            "bajan_en": [],
        }

        # 1) Bajarse pasajeros en el piso actual
        bajan = [p for p in self.pasajeros if p.destino == self.piso_actual]
        for p in bajan:
            p.t_bajada = t
            eventos["bajan_en"].append(self.piso_actual)
        self.pasajeros = [p for p in self.pasajeros if p.destino != self.piso_actual]
        if bajan:
            self.objetivos.discard(self.piso_actual)

        # 2) Subir pasajeros asignados en el piso actual
        cola = personas_esperando_por_piso[self.piso_actual]
        suben = []
        for p in cola:
            if p.ascensor_asignado == self.id and len(self.pasajeros) < self.capacidad:
                suben.append(p)

        for p in suben:
            p.t_subida = t
            self.pasajeros.append(p)
            cola.remove(p)
            self.asignar_parada(p.destino)
            eventos["suben_en"].append(self.piso_actual)

        # 3) Movimiento hacia el próximo objetivo
        objetivo = self.proximo_objetivo()
        if objetivo is None:
            self.direccion = 0
            eventos["piso_despues"] = self.piso_actual
            return eventos

        if objetivo > self.piso_actual:
            self.direccion = 1
            self.piso_actual += 1
        elif objetivo < self.piso_actual:
            self.direccion = -1
            self.piso_actual -= 1
        else:
            self.direccion = 0

        eventos["piso_despues"] = self.piso_actual
        return eventos


# --------- Estrategia: ascensor más cercano ---------

def estrategia_mas_cercano(persona, ascensores, _num_pisos):
    asc = min(ascensores, key=lambda a: abs(a.piso_actual - persona.origen))
    persona.ascensor_asignado = asc.id
    asc.asignar_parada(persona.origen)


# --------- Clase Simulación ---------

class SimulacionAscensores:
    def __init__(
        self,
        num_pisos=16,
        num_ascensores=4,
        prob_llegada=0.2,
        capacidad_ascensor=8,
        semilla=None,
    ):
        self.num_pisos = num_pisos
        self.prob_llegada = prob_llegada
        self.t = 0

        if semilla is not None:
            random.seed(semilla)

        self.ascensores = [
            Ascensor(i, piso_inicial=1, capacidad=capacidad_ascensor)
            for i in range(num_ascensores)
        ]

        self.personas_esperando_por_piso = defaultdict(list)
        self.todas_personas = []
        self.func_estrategia = estrategia_mas_cercano

    def generar_personas(self):
        nuevas = []
        for piso in range(1, self.num_pisos + 1):
            if random.random() < self.prob_llegada:
                destino = piso
                while destino == piso:
                    destino = random.randint(1, self.num_pisos)
                p = Persona(piso, destino, self.t)
                nuevas.append(p)
        return nuevas

    def step(self):
        """Avanza un tick de la simulación y devuelve eventos de todos los ascensores."""
        print(f"\n--- ⏱️ t = {self.t} ---")

        nuevas = self.generar_personas()
        if nuevas:
            print(f"🆕 Nuevas personas: {len(nuevas)}")
        for p in nuevas:
            self.func_estrategia(p, self.ascensores, self.num_pisos)
            self.personas_esperando_por_piso[p.origen].append(p)
            print(f"   👤 Piso {p.origen} → piso {p.destino} (ascensor asignado: {p.ascensor_asignado})")

        self.todas_personas.extend(nuevas)

        eventos = []
        for asc in self.ascensores:
            ev = asc.step(self.t, self.personas_esperando_por_piso)
            eventos.append(ev)

            for piso in ev["suben_en"]:
                print(f"   🛗 Ascensor {asc.id}: 😃 suben en piso {piso}")
            for piso in ev["bajan_en"]:
                print(f"   🛗 Ascensor {asc.id}: 👋 bajan en piso {piso}")

        self.t += 1
        return eventos

    def calcular_resultados(self):
        terminadas = [
            p for p in self.todas_personas
            if p.t_subida is not None and p.t_bajada is not None
        ]

        if not terminadas:
            return {"error": "Nadie terminó el viaje"}

        return {
            "personas_terminadas": len(terminadas),
            "espera_promedio": mean(p.tiempo_espera for p in terminadas),
            "viaje_promedio": mean(p.tiempo_viaje for p in terminadas),
        }


# =========================
#  VENTANA TKINTER (ESTILO MATRIZ)
# =========================

class VisualizadorAscensoresGUI:
    def __init__(self, num_pisos, num_ascensores):
        self.num_pisos = num_pisos
        self.num_ascensores = num_ascensores

        self.root = tk.Tk()
        self.root.title("Simulación de Ascensores 🛗")

        self.lbl_tiempo = tk.Label(self.root, text="t = 0", font=("Segoe UI", 14))
        self.lbl_tiempo.grid(row=0, column=0, columnspan=num_ascensores+1, pady=5)

        # matriz de labels [fila][ascensor]
        self.labels = []
        for fila in range(num_pisos):
            fila_labels = []
            # etiqueta con número de piso
            piso_num = num_pisos - fila
            lbl_piso = tk.Label(self.root, text=f"{piso_num:02d}", font=("Segoe UI", 10))
            lbl_piso.grid(row=fila+1, column=0, padx=4, pady=2)

            for asc in range(num_ascensores):
                lbl = tk.Label(
                    self.root,
                    text=" ",
                    width=3,
                    height=1,
                    font=("Segoe UI Emoji", 16),
                )
                lbl.grid(row=fila+1, column=asc+1, padx=2, pady=2)
                fila_labels.append(lbl)
            self.labels.append(fila_labels)

        self.lbl_leyenda = tk.Label(
            self.root,
            text="🛗 ascensor   😃 suben   👋 bajan",
            font=("Segoe UI", 10),
        )
        self.lbl_leyenda.grid(row=num_pisos+1, column=0, columnspan=num_ascensores+1, pady=5)

    def actualizar(self, eventos, t_actual):
        # borrar todo
        for fila in range(self.num_pisos):
            for asc in range(self.num_ascensores):
                self.labels[fila][asc].config(text=" ")

        # colocar emojis según eventos
        for ev in eventos:
            col = ev["id"]  # columna de ascensor

            if ev["suben_en"]:
                piso = ev["suben_en"][0]
                emoji = "😃"
            elif ev["bajan_en"]:
                piso = ev["bajan_en"][0]
                emoji = "👋"
            else:
                piso = ev["piso_despues"]
                emoji = "🛗"

            fila = self.num_pisos - piso  # piso 16 arriba, piso 1 abajo
            self.labels[fila][col].config(text=emoji)

        self.lbl_tiempo.config(text=f"t = {t_actual}")
        self.root.update_idletasks()


# =========================
#  INTEGRACIÓN SIMULACIÓN + GUI
# =========================

def main():
    NUM_PISOS = 16
    NUM_ASCENSORES = 4
    PASOS_TOTALES = 30        # número de ticks de simulación
    INTERVALO_MS = 700        # velocidad de la animación (ms entre pasos)

    # 🎛 MODO DEMO:
    # True  -> cada ejecución es diferente (recorridos distintos)
    # False -> siempre la misma simulación (útil para comparar resultados)
    MODO_DEMO = True

    if MODO_DEMO:
        semilla = None
    else:
        semilla = 42  # puedes cambiar este número si quieres otra simulación fija

    sim = SimulacionAscensores(
        num_pisos=NUM_PISOS,
        num_ascensores=NUM_ASCENSORES,
        prob_llegada=0.25,
        capacidad_ascensor=8,
        semilla=semilla,
    )

    gui = VisualizadorAscensoresGUI(NUM_PISOS, NUM_ASCENSORES)

    pasos_restantes = {"valor": PASOS_TOTALES}

    def loop():
        if pasos_restantes["valor"] <= 0:
            resultados = sim.calcular_resultados()
            print("\n📊 RESULTADOS FINALES:", resultados)
            return

        eventos = sim.step()              # avanza la simulación
        gui.actualizar(eventos, sim.t-1)  # sim.t ya se ha incrementado dentro de step
        pasos_restantes["valor"] -= 1

        gui.root.after(INTERVALO_MS, loop)

    loop()
    gui.root.mainloop()


if __name__ == "__main__":
    main()
