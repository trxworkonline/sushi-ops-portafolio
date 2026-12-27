# Catálogo inventado: platos, insumos y recetas

BORRADOR (versión 9) del 21-12-2026, escrito por IA (Claude) para que lo revise el dueño del proyecto. Todo es inventado: nombres, recetas, cantidades y precios no son de ninguna cadena.

## En qué se inspira

Se miraron las cartas públicas de cinco cadenas chilenas solo para ver **cómo se organiza una carta, qué rellenos y coberturas se combinan y qué rango de precios hay**. No se copió ningún nombre ni receta.

- Niu Sushi: 14 categorías (Para picar, Special Rolls, Nikkei, Keto, Tempura y Panko, Oriental sin arroz, Veggie, Sashimis y Ceviches, Chirashis, Hosomaki y Nigiri, Postres, Bebidas).
- Marasushi: sushiburger, barcos de piezas, promos por 20, 30 y 40 piezas, entradas, rolls fríos, rolls calientes, rolls sin arroz, platos calientes y adicionales.
- El Japonés: carta larga con barra de tragos, sakes, vinos, cervezas, sashimi, nigiris, makis, platos de fondo, ramen, menú infantil, ensaladas, salsas y postres.
- Kami Sushi y Sushi Blues: tipos de roll de 10 piezas, combos y bebidas.

Lo que se aprende: una carta real tiene entre 70 y 150 platos, con **los mismos pocos rellenos repetidos en muchas combinaciones**, combos que suman varios rolls, rolls sin arroz, platos calientes, bebidas y una barra de tragos.

## Insumos (102)

Unidades: `g` gramos, `ml` mililitros, `un` unidades. **Prioridad:** 1 no se resuelve en el momento (es lo que se deja procesado y listo antes de abrir, la mise en place; los crudos y los congelados no entran aquí); 2 se resuelve con un pedido corto o unas horas; 3 se resuelve en el momento. La vida útil son los días que dura el insumo guardado. **Área:** `cocina`, `barra`, `ambas` (cocina y barra) o `salon` (la mesa, que ven los mesoneros). Cada área tiene su propia prioridad 1, 2 y 3. Los insumos de salón no llevan receta, porque lo que hay en la mesa no sale de una venta. **Paq.:** si el insumo se cuenta por paquete, cuántas unidades trae cada uno (hoy solo el alga nori: 50 hojas); la receta sigue en hojas y el panel lo muestra en paquetes. Un guion es que no se cuenta por paquete.

| id | Insumo | Unidad | Prior. | Vida | Área | Paq. |
|---|---|---|---|---|---|---|
| I01 | Arroz de sushi (crudo) | g | 2 | 180 | cocina | - |
| I02 | Alga nori | un | 3 | 365 | cocina | 50 |
| I03 | Salmón procesado | g | 1 | 3 | cocina | - |
| I04 | Palta para relleno | g | 1 | 4 | cocina | - |
| I05 | Queso crema | g | 1 | 20 | cocina | - |
| I06 | Pepino | g | 2 | 5 | cocina | - |
| I07 | Kanikama | g | 2 | 30 | cocina | - |
| I08 | Camarón apanado (congelado) | g | 3 | 30 | cocina | - |
| I09 | Pollo | g | 2 | 3 | cocina | - |
| I10 | Mayonesa | ml | 2 | 30 | cocina | - |
| I11 | Salsa de soya | ml | 2 | 180 | cocina | - |
| I12 | Salsa teriyaki | ml | 2 | 180 | cocina | - |
| I13 | Salsa agridulce | ml | 2 | 60 | cocina | - |
| I14 | Wasabi | g | 3 | 180 | cocina | - |
| I15 | Jengibre encurtido (cocina) | g | 3 | 60 | cocina | - |
| I16 | Gyoza de cerdo (congelada) | un | 2 | 90 | cocina | - |
| I17 | Harina para tempura | g | 2 | 180 | cocina | - |
| I18 | Verduras para tempura | g | 2 | 4 | cocina | - |
| I19 | Aceite para freír | ml | 2 | 180 | cocina | - |
| I20 | Huevo | un | 2 | 21 | ambas | - |
| I21 | Cebollín | g | 3 | 7 | cocina | - |
| I22 | Edamame (congelado) | g | 2 | 90 | cocina | - |
| I23 | Pollo apanado (congelado) | g | 2 | 30 | cocina | - |
| I24 | Salmón ahumado | g | 2 | 21 | cocina | - |
| I25 | Camarón cocido | g | 2 | 3 | cocina | - |
| I26 | Atún procesado | g | 1 | 3 | cocina | - |
| I27 | Pescado blanco procesado | g | 1 | 2 | cocina | - |
| I28 | Cebolla morada | g | 3 | 7 | cocina | - |
| I29 | Cilantro | g | 3 | 5 | cocina | - |
| I30 | Limón | un | 3 | 14 | ambas | - |
| I31 | Tomate | g | 3 | 5 | cocina | - |
| I32 | Pimentón | g | 3 | 7 | cocina | - |
| I33 | Zanahoria | g | 3 | 14 | cocina | - |
| I34 | Sésamo | g | 3 | 180 | cocina | - |
| I35 | Panko | g | 2 | 180 | cocina | - |
| I36 | Crispy de tempura | g | 2 | 90 | cocina | - |
| I37 | Salsa tare | ml | 2 | 90 | cocina | - |
| I38 | Salsa acevichada | ml | 2 | 14 | cocina | - |
| I39 | Salsa de ají amarillo | ml | 2 | 30 | cocina | - |
| I40 | Salsa de maracuyá | ml | 2 | 30 | cocina | - |
| I41 | Pulpa de maracuyá | ml | 1 | 60 | barra | - |
| I42 | Jarabe de goma | ml | 1 | 60 | barra | - |
| I43 | Pisco | ml | 2 | 365 | barra | - |
| I44 | Sake | ml | 2 | 365 | barra | - |
| I45 | Cerveza (botella) | un | 2 | 180 | barra | - |
| I46 | Bebida cola (lata) | un | 3 | 365 | barra | - |
| I47 | Agua mineral (botella) | un | 3 | 365 | barra | - |
| I48 | Té helado (botella) | un | 3 | 180 | barra | - |
| I49 | Helado | g | 2 | 180 | cocina | - |
| I50 | Mochi | un | 3 | 60 | cocina | - |
| I51 | Plátano frito | g | 2 | 3 | cocina | - |
| I52 | Wakame | g | 2 | 90 | cocina | - |
| I53 | Pasta dinamita (preparada) | g | 2 | 14 | cocina | - |
| I54 | Salsa huancaína | ml | 2 | 7 | cocina | - |
| I55 | Camote | g | 3 | 14 | cocina | - |
| I56 | Calamar apanado (congelado) | g | 2 | 30 | cocina | - |
| I57 | Champiñón | g | 2 | 5 | cocina | - |
| I58 | Palmito | g | 2 | 60 | cocina | - |
| I59 | Choclo | g | 2 | 60 | cocina | - |
| I60 | Atún rojo procesado | g | 1 | 3 | cocina | - |
| I61 | Pulpo cocido | g | 1 | 4 | cocina | - |
| I62 | Jaiba | g | 2 | 30 | cocina | - |
| I63 | Mango | g | 3 | 5 | ambas | - |
| I64 | Repollo morado | g | 3 | 10 | cocina | - |
| I65 | Masago | g | 2 | 60 | cocina | - |
| I66 | Quinua frita | g | 2 | 30 | cocina | - |
| I67 | Lomo de res procesado | g | 1 | 4 | cocina | - |
| I68 | Papas fritas (congeladas) | g | 3 | 180 | cocina | - |
| I69 | Lechuga | g | 3 | 5 | cocina | - |
| I70 | Durazno en conserva | g | 3 | 180 | cocina | - |
| I71 | Ostión procesado | g | 1 | 2 | cocina | - |
| I72 | Tofu | g | 2 | 10 | cocina | - |
| I73 | Fideos de ramen | un | 2 | 90 | cocina | - |
| I74 | Chashu de cerdo | g | 2 | 5 | cocina | - |
| I75 | Caldo miso | ml | 2 | 7 | cocina | - |
| I76 | Pan bao | un | 2 | 30 | cocina | - |
| I77 | Alitas de pollo | g | 2 | 3 | cocina | - |
| I78 | Crema de avellanas | g | 3 | 180 | cocina | - |
| I79 | Tequeño (congelado) | un | 2 | 90 | cocina | - |
| I80 | Espumante | ml | 2 | 365 | barra | - |
| I81 | Vino tinto | ml | 2 | 365 | barra | - |
| I82 | Vino blanco | ml | 2 | 365 | barra | - |
| I83 | Ron blanco | ml | 2 | 365 | barra | - |
| I84 | Gin | ml | 2 | 365 | barra | - |
| I85 | Aperol | ml | 2 | 365 | barra | - |
| I86 | Agua con gas | ml | 3 | 365 | barra | - |
| I87 | Agua tónica (botella) | un | 3 | 365 | barra | - |
| I88 | Menta | g | 1 | 5 | barra | - |
| I89 | Jugo de piña | ml | 3 | 5 | barra | - |
| I90 | Naranja | un | 3 | 10 | barra | - |
| I91 | Cerveza de barril | ml | 2 | 60 | barra | - |
| I92 | Cerveza sin alcohol (botella) | un | 3 | 180 | barra | - |
| I93 | Bebida cola zero (lata) | un | 3 | 365 | barra | - |
| I94 | Gyoza de pollo (congelada) | un | 2 | 90 | cocina | - |
| I95 | Gyoza de camarón (congelada) | un | 2 | 90 | cocina | - |
| I96 | Pulpa de frambuesa | ml | 1 | 60 | barra | - |
| I97 | Palta en láminas | g | 1 | 4 | cocina | - |
| I98 | Jengibre fresco (barra) | g | 2 | 14 | barra | - |
| I99 | Jengibre encurtido (mesa) | g | 2 | 60 | salon | - |
| I100 | Salsa de soya (mesa) | ml | 1 | 180 | salon | - |
| I101 | Salsa teriyaki (mesa) | ml | 1 | 180 | salon | - |
| I102 | Wasabi (mesa) | g | 2 | 180 | salon | - |

## Platos (100) con precio inventado en CLP y receta

Cantidad por plato vendido. Los rolls son de 10 piezas.

### Para picar

| id | Plato | Precio | Receta |
|---|---|---|---|
| P01 | Gyozas de cerdo (5 un) | 4.990 | I16 5 · I11 15 |
| P93 | Gyozas de pollo (5 un) | 4.990 | I94 5 · I11 15 |
| P94 | Gyozas de camarón (5 un) | 5.490 | I95 5 · I11 15 |
| P02 | Camarones apanados (10 un) | 12.990 | I08 200 · I13 40 |
| P03 | Calamares apanados | 9.990 | I56 160 · I37 30 |
| P04 | Palitos de kanikama apanados | 4.490 | I07 120 · I35 30 · I19 40 · I10 30 |
| P05 | Rollitos de plátano (3 un) | 6.990 | I51 120 · I53 60 · I52 10 · I10 15 |
| P06 | Tequeños con salsa tártara (5 un) | 5.990 | I79 5 · I10 25 |
| P07 | Edamame al wok | 5.490 | I22 150 · I11 10 |
| P08 | Tempura de verduras | 5.990 | I17 80 · I18 150 · I19 60 · I20 1 |
| P09 | Pollo crocante con ají amarillo | 7.990 | I23 160 · I39 20 |
| P10 | Alitas crocantes con ensalada | 8.990 | I77 300 · I69 40 · I10 30 |
| P11 | Pan bao de cerdo (2 un) | 7.490 | I76 2 · I74 80 · I13 20 · I04 30 · I28 15 |

### Sashimi, nigiri y ceviche

| id | Plato | Precio | Receta |
|---|---|---|---|
| P12 | Sashimi de salmón (5 cortes) | 7.990 | I03 100 · I14 3 · I15 10 · I11 15 |
| P13 | Sashimi mixto (12 cortes) | 15.990 | I03 90 · I60 60 · I27 60 · I71 30 · I14 5 · I15 20 · I11 20 |
| P14 | Sashimi de pulpo (7 cortes) | 8.990 | I61 140 · I14 3 · I11 15 |
| P15 | Nigiri picante de salmón (2 un) | 5.490 | I01 40 · I03 40 · I10 10 · I29 2 |
| P16 | Nigiri de atún rojo (2 un) | 6.490 | I01 40 · I60 40 · I37 5 |
| P17 | Ceviche de pescado blanco | 8.490 | I27 150 · I28 30 · I29 5 · I30 1 |
| P18 | Tiradito de salmón amarillo | 14.990 | I03 140 · I39 40 · I28 15 · I29 3 · I34 3 · I66 10 |
| P19 | Ceviche mixto (pescado, pulpo, camarón) | 14.990 | I27 100 · I61 60 · I25 40 · I28 25 · I29 5 · I30 1 · I55 40 |

### Rolls fríos

| id | Plato | Precio | Receta |
|---|---|---|---|
| P20 | California | 5.990 | I01 150 · I02 1 · I07 40 · I04 50 · I34 5 |
| P21 | Philadelphia | 7.490 | I01 150 · I02 1 · I03 60 · I05 40 · I06 20 |
| P22 | Yasai (vegetariano) | 6.490 | I01 150 · I02 1 · I04 40 · I31 30 · I06 30 · I05 30 · I21 5 |
| P23 | Atún y palta | 7.490 | I01 150 · I02 1 · I26 60 · I04 40 · I34 5 |
| P24 | Salmón y queso envuelto en palta | 7.490 | I01 150 · I02 1 · I03 60 · I05 30 · I97 60 |
| P25 | Camarón y queso envuelto en palta | 6.490 | I01 150 · I02 1 · I25 30 · I05 30 · I97 60 |
| P26 | Acevichado (camarón envuelto en salmón) | 7.690 | I01 150 · I02 1 · I08 60 · I04 40 · I03 50 · I38 20 |
| P27 | Cítrico | 7.690 | I01 150 · I02 1 · I08 60 · I05 30 · I03 50 · I30 1 |
| P28 | Caribe (envuelto en plátano, con ceviche) | 9.290 | I01 150 · I02 1 · I07 40 · I04 40 · I51 80 · I27 40 · I28 10 · I55 20 |
| P29 | Nikkei de atún | 7.990 | I01 150 · I02 1 · I26 60 · I04 40 · I37 15 · I21 5 |
| P30 | Tropical (atún rojo y mango) | 9.490 | I01 150 · I02 1 · I60 60 · I63 40 · I04 30 · I10 10 |
| P31 | California de atún | 8.490 | I01 150 · I02 1 · I26 40 · I05 30 · I04 40 · I34 5 |
| P32 | Dinamita | 7.890 | I01 150 · I02 1 · I53 50 · I04 40 · I51 80 · I52 10 · I37 15 |
| P33 | Volcán (envuelto en atún rojo, con calamar) | 10.490 | I01 150 · I02 1 · I08 60 · I53 40 · I04 30 · I60 50 · I56 40 · I37 15 · I21 3 |
| P34 | Del mar (con masago y wakame) | 8.690 | I01 150 · I02 1 · I03 60 · I05 30 · I04 40 · I34 8 · I52 10 · I65 10 · I37 15 |

### Rolls calientes (apanados y tempura)

| id | Plato | Precio | Receta |
|---|---|---|---|
| P35 | Pollo panko | 6.990 | I01 120 · I02 1 · I23 60 · I05 30 · I04 40 · I37 20 · I35 20 |
| P36 | Ahumado panko | 6.490 | I01 120 · I02 1 · I25 30 · I24 40 · I05 30 · I04 30 · I35 25 · I37 15 |
| P37 | Salmón tempura | 7.290 | I01 120 · I02 1 · I03 60 · I05 30 · I17 40 · I19 40 · I37 15 |
| P38 | Ají amarillo con crispy | 6.490 | I01 120 · I02 1 · I23 60 · I04 40 · I36 20 · I21 5 · I39 20 |
| P39 | Maki tempura de pollo | 6.490 | I01 120 · I02 1 · I23 60 · I05 30 · I21 5 · I17 40 · I19 40 · I40 20 |
| P40 | Costanera (pollo envuelto en salmón) | 7.990 | I01 120 · I02 1 · I23 50 · I05 30 · I04 30 · I03 50 · I35 20 · I37 15 |
| P41 | Trópico (plátano, huancaína y camote) | 8.490 | I01 120 · I02 1 · I23 50 · I05 30 · I51 60 · I54 25 · I55 25 · I21 3 |
| P42 | Durazno crocante | 8.990 | I01 120 · I02 1 · I23 50 · I05 30 · I70 40 · I21 5 · I35 25 · I40 20 |
| P43 | Furai de champiñón | 6.990 | I01 120 · I02 1 · I57 60 · I05 30 · I21 5 · I17 30 · I19 30 · I04 40 |
| P44 | Veggie tempura envuelto en palta | 6.490 | I01 120 · I02 1 · I05 30 · I18 60 · I32 20 · I17 30 · I19 30 · I97 60 |
| P45 | Palmito vegano | 7.490 | I01 120 · I02 1 · I58 50 · I32 20 · I04 40 · I59 30 · I21 5 |

### Rolls sin arroz

| id | Plato | Precio | Receta |
|---|---|---|---|
| P46 | Salmón sin arroz | 7.990 | I02 1.5 · I03 80 · I05 40 · I06 40 · I04 50 |
| P47 | Fitness de pollo | 6.990 | I02 1.5 · I09 80 · I04 50 · I06 40 · I31 30 |
| P48 | Atlántico (jaiba y plátano, apanado) | 8.990 | I02 1.5 · I07 50 · I62 40 · I51 40 · I05 30 · I21 5 · I35 25 · I19 30 · I37 15 |
| P49 | Vega sin arroz (envuelto en queso) | 8.990 | I02 1.5 · I57 40 · I58 40 · I59 30 · I32 15 · I04 40 · I05 50 |

### Hand rolls

| id | Plato | Precio | Receta |
|---|---|---|---|
| P50 | Hand roll de salmón | 4.990 | I01 50 · I02 1 · I03 50 · I04 30 |
| P51 | Hand roll de camarón | 5.290 | I01 50 · I02 1 · I08 60 · I04 30 · I10 10 |
| P52 | Hand roll de pollo | 4.790 | I01 50 · I02 1 · I23 50 · I04 30 · I37 10 |
| P53 | Hand roll de atún picante | 5.490 | I01 50 · I02 1 · I26 50 · I04 25 · I10 10 |

### Poke, gohan y platos calientes

| id | Plato | Precio | Receta |
|---|---|---|---|
| P54 | Poke de salmón | 8.990 | I01 150 · I03 100 · I04 40 · I06 30 · I22 40 · I34 5 · I11 15 |
| P55 | Poke tropical con mango | 8.490 | I01 150 · I03 100 · I63 40 · I06 30 · I33 20 · I64 30 · I52 10 · I04 30 |
| P56 | Gohan de pollo teriyaki | 7.490 | I01 200 · I09 120 · I12 40 · I21 5 · I33 30 |
| P57 | Yakimeshi de pollo | 8.990 | I01 200 · I09 120 · I20 1 · I11 20 · I21 10 · I19 20 |
| P58 | Arroz al wok con mariscos | 11.990 | I01 200 · I25 40 · I56 80 · I61 60 · I20 1 · I11 25 · I21 10 · I19 30 |
| P59 | Lomo saltado | 11.690 | I67 180 · I68 150 · I01 150 · I31 40 · I28 40 · I11 30 · I19 30 |
| P60 | Pollo katsu | 10.990 | I23 200 · I01 150 · I69 50 · I15 15 · I37 30 |
| P61 | Tallarines salteados con tofu | 9.490 | I73 1 · I72 120 · I33 40 · I32 30 · I11 25 · I19 20 |
| P62 | Ramen miso | 10.990 | I73 1 · I75 350 · I74 80 · I20 1 · I21 10 |
| P63 | Ensalada nikkei | 8.990 | I69 80 · I52 20 · I07 40 · I03 50 · I60 40 · I04 40 · I34 5 |

### Combos (cada uno suma las recetas de los rolls que lo forman)

| id | Plato | Precio | Receta |
|---|---|---|---|
| P64 | Promo 20 clásica (California y Salmón-queso en palta) | 12.990 | I01 300 · I02 2 · I07 40 · I04 50 · I97 60 · I34 5 · I03 60 · I05 30 |
| P65 | Promo 20 caliente (Pollo panko y Ahumado panko) | 11.990 | I01 240 · I02 2 · I23 60 · I05 60 · I04 70 · I37 35 · I35 45 · I25 30 · I24 40 |
| P66 | Promo 30 mixta (California, Acevichado y Pollo panko) | 19.990 | I01 420 · I02 3 · I07 40 · I04 130 · I34 5 · I08 60 · I03 50 · I38 20 · I23 60 · I05 30 · I37 20 · I35 20 |
| P67 | Promo 30 premium (California, Philadelphia y Acevichado) | 22.990 | I01 450 · I02 3 · I07 40 · I04 90 · I34 5 · I03 110 · I05 40 · I06 20 · I08 60 · I38 20 |
| P68 | Combo 40 piezas (Philadelphia, Pollo panko, Ahumado panko y California) | 28.990 | I01 540 · I02 4 · I03 60 · I24 40 · I05 100 · I06 20 · I23 60 · I04 120 · I37 35 · I35 45 · I25 30 · I07 40 · I34 5 |
| P69 | Barco 30 piezas con 5 gyozas (California, Costanera y Trópico) | 24.990 | I01 390 · I02 3 · I07 40 · I04 80 · I34 5 · I23 100 · I05 60 · I03 50 · I35 20 · I37 15 · I51 60 · I54 25 · I55 25 · I21 3 · I16 5 · I11 15 |
| P70 | Combo 3 hand rolls (salmón, camarón y pollo) | 13.990 | I01 150 · I02 3 · I03 50 · I04 90 · I08 60 · I10 10 · I23 50 · I37 10 |
| P95 | Combo 30 piezas, combinación A (California, Philadelphia y Pollo panko) | 19.990 | I01 420 · I02 3 · I03 60 · I04 90 · I05 70 · I06 20 · I07 40 · I23 60 · I34 5 · I35 20 · I37 20 |
| P96 | Combo 30 piezas, combinación B (California, Salmón-queso en palta y Pollo panko) | 20.490 | I01 420 · I02 3 · I03 60 · I04 90 · I97 60 · I05 60 · I07 40 · I23 60 · I34 5 · I35 20 · I37 20 |
| P97 | Combo 30 piezas, combinación C (Philadelphia, Acevichado y Pollo panko) | 21.490 | I01 420 · I02 3 · I03 110 · I04 80 · I05 70 · I06 20 · I08 60 · I23 60 · I35 20 · I37 20 · I38 20 |

### Postres

| id | Plato | Precio | Receta |
|---|---|---|---|
| P71 | Helado frito | 4.490 | I49 100 · I17 40 · I19 40 |
| P72 | Mochi (3 un) | 3.990 | I50 3 |
| P73 | Tequeños de crema de avellanas (5 un) | 6.490 | I79 5 · I78 60 |

### Bebidas

| id | Plato | Precio | Receta |
|---|---|---|---|
| P74 | Bebida cola | 1.900 | I46 1 |
| P75 | Bebida cola zero | 1.900 | I93 1 |
| P76 | Agua mineral | 1.500 | I47 1 |
| P77 | Agua con gas | 1.600 | I86 330 |
| P78 | Té helado | 2.200 | I48 1 |
| P79 | Cerveza (botella) | 3.200 | I45 1 |
| P80 | Cerveza sin alcohol | 3.200 | I92 1 |
| P81 | Cerveza de barril (500 ml) | 6.200 | I91 500 |

### Tragos y vinos

| id | Plato | Precio | Receta |
|---|---|---|---|
| P82 | Pisco sour | 6.900 | I43 60 · I30 2 · I42 20 · I20 1 |
| P83 | Maracuyá sour | 7.200 | I43 60 · I41 40 · I30 1 · I42 15 · I20 1 |
| P84 | Mojito clásico | 7.500 | I83 60 · I30 1 · I88 8 · I42 20 · I86 100 |
| P98 | Mojito de maracuyá | 7.900 | I83 60 · I30 1 · I88 8 · I42 10 · I41 40 · I86 100 |
| P99 | Mojito de frambuesa | 7.900 | I83 60 · I30 1 · I88 8 · I42 10 · I96 40 · I86 100 |
| P100 | Mojito de mango | 7.900 | I83 60 · I30 1 · I88 8 · I42 10 · I63 60 · I86 100 |
| P85 | Gin tonic | 8.500 | I84 60 · I87 1 |
| P86 | Spritz de aperol | 7.900 | I85 60 · I80 90 · I86 60 |
| P87 | Pisco punch | 7.200 | I43 60 · I89 60 · I30 1 · I86 60 |
| P88 | Copa de espumante | 4.900 | I80 120 |
| P89 | Copa de vino tinto | 5.500 | I81 150 |
| P90 | Copa de vino blanco | 5.500 | I82 150 |
| P91 | Sake (copa) | 4.500 | I44 90 |
| P92 | Trago tropical (ron, piña y naranja) | 7.500 | I83 50 · I89 80 · I90 1 · I42 10 |

## Reglas de cocina acordadas (17-12)

- **Rolls sin arroz:** llevan 1,5 hojas de nori, porque una sola es muy delicada y se rompe.
- **Rolls fritos** (los calientes con panko o tempura y los hand rolls): llevan 30 g menos de arroz que uno normal. Un roll normal usa 150 g y uno frito 120 g; en un hand roll, de 80 g pasa a 50 g.
- Los combos suman las recetas ya corregidas de los rolls que los forman.
- **Palta en dos insumos (21-12):** la palta no se procesa, se pesa tal cual y se cuenta como prioridad 1. Se separa en *palta en láminas* (la que envuelve el roll por fuera: los tres rolls "envuelto en palta" y los combos que los incluyen) y *palta para relleno* (la que va dentro, en hand rolls y en bowls). Así se controla cada uso por separado.

- **Áreas y jengibre (21-12):** el jengibre son tres insumos distintos, uno por área: encurtido de cocina (I15, el de los sashimis), fresco de barra (I98, sin tragos con receta todavía) y encurtido de mesa (I99). La soya, el teriyaki y el wasabi de mesa (I100 a I102) son aparte de los de cocina, porque son otras botellas y otro conteo. En la barra la prioridad 1 es lo que se deja listo antes de abrir: jarabe de goma, menta y las pulpas de maracuyá y frambuesa.

- **Camarón apanado por peso (21-12):** las bolsas no traen un número exacto de camarones, así que se miden en gramos. Se supuso 20 g por camarón apanado: una porción de 10 es 200 g y los rolls con 3 camarones llevan 60 g. El camarón cocido (I25) también va por peso, a 10 g cada uno: 4 camarones son 40 g y 3 son 30 g.
- **Alga nori en paquetes (21-12):** se gasta en hojas (1, 1,5, 2 o 3 por plato) pero se cuenta en paquetes de unas 50 hojas.

## Detalles que no son casualidad

- **Variantes con SKU propio:** gyozas de cerdo, de pollo y de camarón; combos de 30 piezas en combinación A, B y C; y mojito clásico, de maracuyá, de frambuesa y de mango. Cada variante es un plato aparte con su receta, como pasa en Bsale.

- **Insumos compartidos:** el arroz está en 49 platos y la palta (entre las dos formas) en 41, así que unas pocas ventas fuertes mueven los mismos insumos.
- **Combos:** se guardan como un plato más con la receta sumada. Bsale registra el combo como una sola fila.
- **Rolls sin arroz, platos calientes y ramen** muestran que no todo lleva arroz.
- **Bebidas y tragos** se descuentan con unidad y receta, igual que la comida. El huevo del pisco sour también cuenta.
- **Insumos de vida corta** (salmón, pescado blanco, ostión, pulpo) sirven para probar el máximo de cada insumo.

## Fuera de este catálogo a propósito

- Recetas dentro de recetas (cómo se hace la pasta dinamita o la salsa acevichada). Cada preparado cuenta como un insumo.
- Rendimiento al descongelar.
- Mínimo y máximo por insumo: se definen después de calcular los promedios, como días de cobertura.
