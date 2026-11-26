# 003 · Lámina impulsada por sonido

Prueba v1. Un golpe seco impulsa una lámina suspendida en un eje. La señal PCM
del WAV se mide en ventanas de 200 muestras a 48 kHz. La energía de cada
ventana excita el péndulo y el amortiguamiento reduce la oscilación en el
silencio. La cámara, el metal satinado y la iluminación son propuestas para
esta prueba.

## Reproducción

Ejecutar desde esta carpeta con Blender 5.2 y FFmpeg. El script crea
`renders/v1/` en una copia limpia. Esa carpeta contiene los resultados locales
de la prueba y queda fuera de Git.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python .\crear_prueba.py
& $blender -b --factory-startup --disable-autoexec .\renders\v1\003-lamina-v1.blend -a
ffmpeg -nostdin -n -framerate 24 -start_number 1 -i renders/v1/fotograma-%04d.png -i renders/v1/golpe-v1.wav -map 0:v -map 1:a -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart renders/v1/003-lamina-v1.mp4
```

## Estado

Render local verificado con video y audio, 4 s, 432 × 768, 24 fps. El golpe
empieza en 0,75 s. El ángulo va de 0° a +18,5°, vuelve hasta −8,7° y termina
a menos de 0,1° de la vertical.

Siguiente paso: ver la v1 con sonido y decidir si el golpe se percibe como
causa del movimiento y si la lámina transmite el peso buscado.
