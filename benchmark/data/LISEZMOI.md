# Données du benchmark

`iga-jama-proverbes-devinettes.tsv` : copie du fichier de DANÈ (`data/expressions/`), qui reprend
le recueil **Dayɩlɛɛ kɩnɩ Kuuro yɩra paasinii — Les proverbes et devinettes**, Iga Jama
(Tansila, Burkina Faso), avec le soutien de SIL Mali et Burkina Faso.
Licence **CC BY 4.0** (http://creativecommons.org/licenses/by/4.0/) : toute réutilisation doit
citer Iga Jama et le recueil.

Modifications : voir le LISEZMOI de DANÈ (extraction du PDF, apostrophes simples, NFC). Le
benchmark dégrade en plus chaque phrase en ASCII (`degrade()` dans `tonal_benchmark.py`) ; les
phrases d'origine restent la référence.
