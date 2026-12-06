@echo off
rem Lanceur de la commande sentiment : appelle le Python embarque de ce dossier, jamais un autre Python.
rem -I : mode isole (ignore PYTHONPATH, le dossier courant et le site utilisateur).
"%~dp0python\python.exe" -I -c "import sys; from sentiment_app.cli import main; sys.exit(main())" %*
exit /b %ERRORLEVEL%
