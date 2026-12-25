# Bot de ofertas de boosting para Eldorado.gg

Vigila las solicitudes de boosting que recibes como seller, calcula el precio con tus reglas y envía la oferta.
Python 3.11 o superior, sin dependencias.

## Puesta en marcha

1. En Eldorado, suscríbete a las categorías que haces (solo recibes solicitudes de esas).
2. Crea credenciales en <https://www.eldorado.gg/dashboard/seller-api> (requiere ser seller verificado).
3. Guárdalas en tu equipo. El comando las comprueba con Eldorado y crea `.env`; no se las pases a nadie:

```bash
python3 bot.py login
```

4. Abre el panel, pon el cambio euro/dólar y tus precios, y guarda:

```bash
python3 bot.py panel
```

5. Simula. Cuando los precios sean correctos, marca «Precios revisados» en el panel y pasa a real:

```bash
python3 bot.py run
```

```bash
python3 bot.py run --live
```

En Windows usa `py` en lugar de `python3`.

El panel empieza con Rocket League (`config.rocketleague.json`) y permite añadir cualquier juego y categoría.
Un precio vacío significa que no haces ese rango. Los cambios guardados se aplican solos al bot en marcha,
pero no modifican ofertas ya enviadas. `config.example.json` es otro ejemplo (Valorant) con precios inventados.

Sin `--live` nunca se envía nada. `--live` exige además «Precios revisados» (`prices_reviewed`).
Eldorado no tiene entorno de pruebas: empieza con `"max_offers_per_hour": 1`.

## Encontrar ids y etiquetas

```bash
python3 bot.py games valorant
```

```bash
python3 bot.py form 32
```

```bash
python3 bot.py form 32 0
```

El primero da el id del juego, el segundo sus categorías y el tercero los campos de una categoría.

## Reglas (para editar `config.json` a mano)

Con `"currency": "EUR"` los importes van en euros y se envían en dólares usando `usd_per_eur`, que actualizas tú.

Se aplica la primera regla del juego y categoría que acepte la solicitud.

| Campo | Qué hace |
| --- | --- |
| `match` / `exclude` | Valores aceptados o rechazados por campo, p. ej. `{"Server": ["EU"]}` |
| `price` tipo `ladder` | Tabla `steps` de `[rango, precio hasta el siguiente]`; suma los tramos entre `from` y `to` |
| `price` tipo `per_unit` | `quantity` por `rate`, o por `rates` según el campo `rates_by` |
| `price` tipo `fixed` | `amount` fijo |
| `extras` | Recargo `percent` o `add` por `"Campo"` o `"Campo=Valor"`; `{}` = sin recargo, `null` = no lo acepto |
| `ignore` | Campos que no afectan al precio |
| `min_price` / `max_price` | Suelo del precio; por encima del techo no se oferta |
| `delivery` | Plazo según las unidades (rangos o cantidad); `up_to` es inclusivo |
| `message` | Opcional; solo se envía si la solicitud lo admite. Sin enlaces ni contacto externo |

Si la solicitud trae un campo que no está en ninguna parte de la regla, se salta en vez de cobrar de menos.

## Seguridad ante fallos

`state.json` guarda lo ya tratado para no duplicar ofertas al reiniciar. Si se corta la conexión al enviar,
la oferta queda como `unknown`, no se reintenta y el log te da el enlace para revisarla. Usa una sola instancia a la vez.

## Tests

```bash
python3 -m unittest
```
