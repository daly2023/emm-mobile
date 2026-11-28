/// Petites mises en forme de dates, en français, sans dépendance supplémentaire.
library;

const _days = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'];
const _months = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];

String two(int n) => n.toString().padLeft(2, '0');

String formatTime(DateTime d) => '${two(d.hour)}:${two(d.minute)}';

/// « samedi 14 mars · 10:00 »
String formatDayTime(DateTime d) => '${_days[d.weekday - 1]} ${d.day} ${_months[d.month - 1]} · ${formatTime(d)}';

/// « Aujourd'hui », « Demain » ou « samedi 14 mars ».
String formatDay(DateTime d) {
  final now = DateTime.now();
  final today = DateTime(now.year, now.month, now.day);
  final day = DateTime(d.year, d.month, d.day);
  final diff = day.difference(today).inDays;
  if (diff == 0) return "Aujourd'hui";
  if (diff == 1) return 'Demain';
  if (diff == -1) return 'Hier';
  return '${_days[d.weekday - 1]} ${d.day} ${_months[d.month - 1]}';
}
