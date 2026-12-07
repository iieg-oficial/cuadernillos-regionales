
# Muestra representativa: metropolitana, costa, norte, sur y valles
SAMPLE := "12 9 1 6 10"

default:
    just --list --unsorted

# Instala dependencias y configura el entorno completo
[group("setup")]
setup:
    uv sync
    chmod +x .githooks/*
    pre-commit install
    pre-commit install --hook-type commit-msg

# Genera los cuadernillos de todas las regiones
[group("dev")]
run:
    uv run python main.py

# Genera el cuadernillo de una región específica
[group("dev")]
run-one clave:
    uv run python main.py --region {{clave}}

# Genera una sola sección; sin clave, para todas las regiones
[group("dev")]
seccion nombre clave:
    uv run python main.py --seccion {{nombre}} {{ if clave != "" { "--region " + clave } else { "" } }}

# Genera los cuadernillos de una muestra representativa
[group("dev")]
run-sample:
    #!/usr/bin/env bash
    set -euo pipefail
    for clave in {{ SAMPLE }}; do
        echo "==> $clave"
        uv run python main.py --region "$clave"
    done

# abre un archivo específico
[group("dev")]
open-one clave:
   open "$(ls -t output/pdf/{{clave}}_*cuadernillo*/*.pdf | head -1)"

# Genera los cuadernillos finales en output/pdf/prod con dos pasadas de xelatex; reanuda desde una clave si se le pasa
[group("prod")]
prod-run desde="":
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -n "{{ desde }}" ]; then
        uv run python main.py --prod --desde "{{ desde }}"
    else
        uv run python main.py --prod
    fi

# Genera un rango de cuadernillos finales por clave, ambos extremos incluidos
[group("prod")]
prod-run-range desde hasta:
    uv run python main.py --prod --desde {{desde}} --hasta {{hasta}}

# Genera un solo cuadernillo final en output/pdf/prod
[group("prod")]
prod-run-one clave:
    uv run python main.py --prod --region {{clave}}

# Abre un cuadernillo final de output/pdf/prod
[group("prod")]
prod-open-one clave:
    open "$(ls -t output/pdf/prod/{{clave}}_*.pdf | head -1)"

# Borra mapas y gráficas para volver a descargarlos o regenerarlos; pide confirmación
[group("clean")]
clean-data:
    #!/usr/bin/env bash
    set -euo pipefail
    dirs=(assets/maps output/maps output/charts)
    echo "Se va a borrar:"
    for d in "${dirs[@]}"; do
        if [ -d "$d" ]; then
            printf '  %-16s %s\n' "$d" "$(du -sh "$d" | cut -f1)"
        else
            printf '  %-16s (no existe)\n' "$d"
        fi
    done
    echo
    echo "assets/maps se vuelve a bajar de Drive en la siguiente corrida;"
    echo "output/maps y output/charts se regeneran solos."
    read -r -p "Escribe 'borrar' para confirmar: " respuesta
    if [ "$respuesta" != "borrar" ]; then
        echo "Cancelado, no se borró nada."
        exit 0
    fi
    rm -rf "${dirs[@]}"
    echo "Listo."

# Revisa estilo y formato con ruff
[group("format code")]
lint:
    uv run ruff check .
    uv run ruff format --check .

# Corrige automáticamente los errores de estilo y formato
[group("format code")]
fix:
    uv run ruff check --fix .
    uv run ruff format .

# Ejecuta la suite de pruebas
[group("test")]
test:
    uv run pytest

# Verifica con SQL independiente los valores de demografía y economía de una región
[group("test")]
verificar clave:
    uv run python -m scripts.verificar_region --region {{clave}}
