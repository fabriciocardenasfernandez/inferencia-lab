# Publicar InferenciaLab en GitHub Pages

El proyecto está preparado para el nombre provisional **inferencia-lab**. El nombre definitivo puede decidirse después. Las rutas son relativas para que funcione tanto en un repositorio como tras cambiarle el nombre.

## Estado de esta entrega

Repositorio creado: https://github.com/fabriciocardenasfernandez/inferencia-lab. La publicación se realiza mediante el flujo de GitHub Actions incluido. Comprueba su resultado y consulta el enlace final en Settings → Pages.

## Publicación

1. Crear en tu cuenta un repositorio llamado `inferencia-lab` o el nombre provisional que prefieras. Con GitHub Free, Pages está disponible en repositorios públicos.
2. Subir **el contenido de esta carpeta**, incluyendo `.github/workflows/pages.yml`, a la rama `main`. No colocar una carpeta adicional por encima de estos archivos.
3. En el repositorio, abrir **Settings → Pages → Build and deployment → Source** y seleccionar **GitHub Actions**.
4. Abrir **Actions**, elegir **Publicar InferenciaLab en GitHub Pages** y ejecutar el flujo con **Run workflow** si no se inició al subir el código.
5. Esperar a que el flujo termine correctamente. La dirección publicada aparece en el despliegue de `github-pages` y en Settings → Pages. Utilizar esa dirección exacta como enlace final.

El nombre del repositorio es provisional y puede modificarse después.

## Cambiar el nombre después

Puedes cambiar el nombre del repositorio en **Settings → General → Repository name** y ejecutar otra vez el flujo de publicación. Las rutas relativas no dependen del nombre `inferencia-lab`. El enlace final debe consultarse de nuevo en Pages; no asumas que el enlace anterior de la página seguirá funcionando.

## Archivos que deben quedar en la raíz del repositorio

- `.github/workflows/pages.yml`
- `dist/` con `index.html`, `style.css`, `app.js`, `motor_inferencia.py`, `runtime.json`, `favicon.svg` y `.nojekyll`.
- `app.py`, `motor_inferencia.py`, `tests/` y `README.md` para desarrollo y ejecución local.

La página conserva la retirada de los enlaces «Proyecto Python» y «Descargar proyecto Python». El motor sigue escrito en Python: en GitHub Pages se ejecuta dentro del navegador mediante Pyodide. Se requiere Internet para cargar ese entorno. El código del repositorio público podrá consultarse en GitHub.

GitHub Pages aloja archivos estáticos; no ejecuta `app.py`. El servidor local es una opción independiente y sigue funcionando con `python app.py`.

## Referencias oficiales

- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
