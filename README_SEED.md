# 📦 Datos de ejemplo (SEED) — EXODUS Contable

Archivos SQL para poblar la base de datos con datos realistas de una PYME colombiana.

## Archivos

| Archivo | Contenido |
|---------|-----------|
| `seed_usuarios.sql` | 4 usuarios (admin, contador, auxiliar, rrhh) |
| `seed_etiquetas_parametros.sql` | Etiquetas de producto/impuesto y parámetros |
| `seed_productos.sql` | 10 productos con stock y movimientos (entradas/ventas) |
| `seed_contabilidad.sql` | 5 terceros, 5 asientos contables, 3 gastos deducibles |
| `seed_nomina.sql` | 5 empleados, periodo enero 2025 liquidado, novedades |

## Contraseñas de los usuarios de ejemplo

Todos los usuarios tienen la misma contraseña de prueba: `Exodus2025!`

- `admin` / `Exodus2025!` — Administrador
- `contador` / `Exodus2025!` — Contador
- `auxiliar` / `Exodus2025!` — Auxiliar
- `rrhh` / `Exodus2025!` — Recursos Humanos

> ⚠️ Cambia estas contraseñas antes de usar en producción.

## Cómo cargar los datos

### Opción 1: Desde la línea de comandos (MySQL/MariaDB)

```bash
# 1. Asegúrate de que MySQL/MariaDB esté encendido
# 2. Ejecuta los archivos en orden:
mysql -u root -p sistema_contable < seed_usuarios.sql
mysql -u root -p sistema_contable < seed_etiquetas_parametros.sql
mysql -u root -p sistema_contable < seed_productos.sql
mysql -u root -p sistema_contable < seed_contabilidad.sql
mysql -u root -p sistema_contable < seed_nomina.sql
```

### Opción 2: Desde phpMyAdmin / HeidiSQL

1. Abre el gestor de base de datos
2. Selecciona la base `sistema_contable`
3. Ve a la pestaña "SQL" o "Importar"
4. Sube cada archivo en el orden indicado arriba

## Qué podrás ver luego de cargar

- **Dashboard**: KPIs con ventas, inventario y productos con stock bajo
- **Inventario**: 10 productos con movimientos de entrada y venta
- **Contabilidad**: 5 asientos (4 contabilizados, 1 borrador), balance de comprobación cuadrado
- **Nómina**: 5 empleados, periodo enero 2025 liquidado con totales de devengado, deducciones, aportes y neto
- **Configuración**: Etiquetas y parámetros legales de nómina (SMMLV, UVT, ARL, etc.)

## Notas

- Los archivos usan `INSERT IGNORE` para evitar errores si ejecutas más de una vez.
- Las claves foráneas se respetan (ej. los asientos usan cuentas del PUC que ya deben existir desde `puc_colombia.csv`).
- Si el PUC no está cargado, ejecuta primero la app (`python run.py`) para que se cargue el catálogo de cuentas.
