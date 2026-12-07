import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import itertools 
import matplotlib.colors as mcolors

# Configuración de la figura
fig, ax = plt.subplots()
fig.patch.set_facecolor('black') 
ax.set_facecolor('black')
ax.set_xlim(-20, 20)
ax.set_ylim(-15, 15)
ax.set_aspect('equal')
ax.axis('off')

t_dense = np.linspace(0, 2 * np.pi, 2000)
x_dense = 16 * np.sin(t_dense)**3
y_dense = 13 * np.cos(t_dense) - 5 * np.cos(2*t_dense) - 2 * np.cos(3*t_dense) - np.cos(4*t_dense)

dx = np.diff(x_dense)
dy = np.diff(y_dense)
dist = np.sqrt(dx**2 + dy**2)
cum_dist = np.insert(np.cumsum(dist), 0, 0)

# Mantenemos los 45 puntos para buena separación
N_PUNTOS = 45
target_dists = np.linspace(0, cum_dist[-1], N_PUNTOS, endpoint=False)
x = np.interp(target_dists, cum_dist, x_dense)
y = np.interp(target_dists, cum_dist, y_dense)

texto = "I Love You"
elementos = []
glow_elementos = [] # Capa de resplandor

# Crear un mapa de colores "Cyber Pastel"
colors = ['#ff1493', '#ff69b4', '#ffb6c1', '#ffffff', '#ffb6c1', '#ff69b4', '#ff1493']
custom_cmap = mcolors.LinearSegmentedColormap.from_list("cyber_pink", colors)

# Crear los objetos de texto
for i in range(N_PUNTOS):
    # Asignar un color basado en la altura del punto en el corazón
    color_val = (y[i] - np.min(y)) / (np.max(y) - np.min(y))
    c = custom_cmap(color_val)
    
    # Text glow (capa base, difuminada y más grande)
    obj_glow = ax.text(x[i], y[i], texto, fontsize=9, color=c, fontweight='bold', ha='center', va='center', alpha=0)
    glow_elementos.append(obj_glow)
    
    # Text core (capa superior, más blanca)
    # Mezclamos el color base con blanco para que resalte
    core_color = 'white' if color_val > 0.8 else c
    obj = ax.text(x[i], y[i], texto, fontsize=9, color=core_color, fontweight='bold', ha='center', va='center', alpha=0)
    elementos.append(obj)

def update(frame):
    N = len(elementos)
    
    for i in range(N):
        age = frame - i
        blink = 0.4 + 0.6 * abs(np.sin(frame * 0.4 + i * 0.2))
        
        if age < 0:
            alpha = 0.0
            size = 1
        else:
            # Sincronizar el tamaño con la visibilidad
            periodic_age = age % N
            
            if periodic_age == 0:
                alpha = 0.0
                size = 1
            elif periodic_age <= 5:
                # Aparece y se agranda
                alpha = blink
                size = 1 + 8 * (periodic_age / 5.0)
            elif periodic_age >= N - 5:
                # Se achica para desaparecer
                time_until_disappear = N - periodic_age
                alpha = blink
                size = 1 + 8 * (time_until_disappear / 5.0)
            else:
                # Visible normal
                alpha = blink
                size = 9
                
        # Actualizar texto principal
        elementos[i].set_alpha(alpha)
        elementos[i].set_fontsize(size)
        
        # Actualizar efecto glow
        glow_elementos[i].set_alpha(alpha * 0.35) # Menos opaco
        glow_elementos[i].set_fontsize(size * 1.5) # Más grande
            
    return elementos + glow_elementos

# Animación infinita y veloz
ani = FuncAnimation(fig, update, frames=itertools.count(), interval=30, blit=True, save_count=100)
plt.show()