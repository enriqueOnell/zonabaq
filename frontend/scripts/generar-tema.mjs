/**
 * Genera `src/theme.css` con los roles de color de Material 3 a partir de la
 * semilla cívica de ZonaBQuilla (#1D4ED8). Los roles que el DESIGN.md fija
 * explícitamente se sobrescriben en `src/app.css` con los hex exactos.
 *
 * Uso: node scripts/generar-tema.mjs
 */
import { DynamicScheme, Hct, Variant } from "@ktibow/material-color-utilities-nightly";
import { colors, genCSS } from "m3-svelte/etc/colors";

const semilla = Hct.fromInt(0xff1d4ed8);

const esquema = (isDark) =>
  new DynamicScheme({
    sourceColorHct: semilla,
    variant: Variant.FIDELITY,
    contrastLevel: 0,
    isDark,
    specVersion: "2025",
  });

process.stdout.write(genCSS(esquema(false), esquema(true), colors));
