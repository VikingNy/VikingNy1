#!/bin/sh
# Składa wersję dla Tampermonkey/Violentmonkey z slownik.js i tlumacz.js.
cd "$(dirname "$0")"
{
  cat <<'NAG'
// ==UserScript==
// @name         Tłumacz PL dla Claude
// @namespace    tlumacz-pl
// @version      0.1.0
// @description  Tłumaczy zakładki, menu i przyciski claude.ai na polski (przycisk PL: włącz/wyłącz)
// @match        https://claude.ai/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==
NAG
  cat slownik.js
  echo
  cat tlumacz.js
} > tlumacz-pl.user.js
