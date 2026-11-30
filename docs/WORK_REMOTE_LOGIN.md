# Acces grafic XILON de pe Android

Procedură manuală pentru Debian, cu un cont Linux dedicat, fără root pentru browser. Nu deschide portul VNC în firewall. Folosește cheia SSH și verifică cheia serverului.

Instalează pe server: tigervnc-standalone-server, tigervnc-tools, openbox, xauth și dependențele Playwright. Configurează parola VNC cu `vncpasswd` direct în terminal. Pornește o sesiune TigerVNC cu:

```sh
tigervncserver :9 -localhost yes -geometry 1024x768 -depth 24 -xstartup /usr/bin/openbox
```

Verifică prin `ss -ltn` că portul 5909 ascultă exclusiv pe loopback. Dacă nu, oprește sesiunea. În Termux, cu cheia SSH configurată:

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5909:127.0.0.1:5909 UTILIZATOR@SERVER
```

Conectează un client VNC Android la 127.0.0.1:5909. Nu dezactiva verificarea cheii SSH.

Într-o a doua sesiune SSH, din proiect, cu mediul Python activ și workerul oprit pentru a evita scrieri concurente:

```sh
export DISPLAY=:9
export XILON_WORK_PERSIST_SESSION=1
export XILON_WORK_LOGIN_URLS='{"play":"https://play.google.com/console/"}'
python -m xilon.work_login play
```

Introdu parola exclusiv în browser și finalizează verificarea manuală. Tastează SALVEAZA în terminal numai după autentificare. Configurează workerul cu XILON_WORK_PROFILE=play și directorul privat identic. Nu transmite fișierele session-*.json. Acordul separat XILON_WORK_SHARE_AUTHENTICATED_TEXT=1 permite transmiterea textului paginii către furnizorul AI; nu activa fără a accepta acest transfer. Browserul agentului rămâne restricționat și nu garantează funcționarea consolei autentificate.

La final: `tigervncserver -kill :9`, închide tunelul SSH și repornește workerul. Procedura necesită verificare pe VM; nu este instalată automat și nu garantează acceptarea autentificării de către Google.
