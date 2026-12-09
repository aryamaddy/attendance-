import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';
import 'api_client.dart';

enum SyncState { localDraft, pendingSync, syncing, synced, failed, conflict }

class OfflineAttendanceQueue {
  static const String _queueKey = 'offline_attendance_queue';
  final ApiClient _apiClient = ApiClient();

  Future<void> enqueueSession(Map<String, dynamic> payload) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getStringList(_queueKey) ?? [];
    final item = {
      'idempotency_key': payload['idempotency_key'] ?? const Uuid().v4(),
      'sync_state': SyncState.pendingSync.name,
      'payload': payload,
    };
    raw.add(jsonEncode(item));
    await prefs.setStringList(_queueKey, raw);
  }

  Future<int> syncPending() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getStringList(_queueKey) ?? [];
    if (raw.isEmpty) return 0;

    final remaining = <String>[];
    int syncedCount = 0;

    for (final entry in raw) {
      final item = jsonDecode(entry) as Map<String, dynamic>;
      final payload = Map<String, dynamic>.from(item['payload'] as Map);
      payload['idempotency_key'] = item['idempotency_key'];

      try {
        await _apiClient.submitAttendance(payload);
        syncedCount++;
      } catch (_) {
        item['sync_state'] = SyncState.failed.name;
        remaining.add(jsonEncode(item));
      }
    }

    await prefs.setStringList(_queueKey, remaining);
    return syncedCount;
  }
}
