# Armador de horarios

Aplicación de escritorio hecha con **Flet 1.0.3** para armar y comparar horarios escolares a partir del catálogo en CSV (`PA_PRIMAVERA_2027_CU2_ICC.csv`), con persistencia local en SQLite (`horarios.db`).

## Características principales

- Vista de cuadrícula semanal y listado de secciones filtrable por materia, NRC, profesor o bloque horario.
- Detección automática de empalmes y materias duplicadas.
- Soporte para múltiples horarios (crear, renombrar, cambiar y eliminar).
- Modo claro y oscuro con persistencia en base de datos.

## Cómo ejecutar

### 1. Crear y activar un entorno virtual (opcional, recomendado)

```bash
python3 -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Iniciar la aplicación

```bash
python main.py  # o flet run ( dentro de la carpeta del proyecto )
```

También puedes ejecutarla con la CLI de Flet:

```bash
flet run main.py
```

## Pruebas

```bash
python -m unittest discover -s tests
```
