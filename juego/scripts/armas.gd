class_name Armas
## Ficha de cada arma. dispersion en grados; largo = distancia de la empuñadura a la boca del cañón.

const FICHAS := {
	"pistola": {"nombre": "Pistola", "malla": "arma_pistola", "sonido": "pistola", "dano": 26.0, "cadencia": 0.2, "cargador": 12, "balas": 1, "dispersion": 0.7, "alcance": 90.0, "auto": false, "recarga": 1.3, "retroceso": 0.9, "boca": Vector3(0, 0.057, 0.2)},
	"subfusil": {"nombre": "Subfusil", "malla": "arma_subfusil", "sonido": "subfusil", "dano": 15.0, "cadencia": 0.085, "cargador": 30, "balas": 1, "dispersion": 1.9, "alcance": 80.0, "auto": true, "recarga": 1.6, "retroceso": 0.5, "boca": Vector3(0, 0.06, 0.45)},
	"escopeta": {"nombre": "Recortada", "malla": "arma_escopeta", "sonido": "escopeta", "dano": 15.0, "cadencia": 0.55, "cargador": 2, "balas": 8, "dispersion": 4.2, "alcance": 32.0, "auto": false, "recarga": 1.5, "retroceso": 2.6, "boca": Vector3(0, 0.064, 0.47)},
}
