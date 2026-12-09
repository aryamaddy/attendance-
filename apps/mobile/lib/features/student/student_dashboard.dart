import 'package:flutter/material.dart';
import '../../core/api_client.dart';

class StudentDashboard extends StatefulWidget {
  final String studentName;
  const StudentDashboard({super.key, required this.studentName});

  @override
  State<StudentDashboard> createState() => _StudentDashboardState();
}

class _StudentDashboardState extends State<StudentDashboard> {
  final _api = ApiClient();
  int _navIndex = 0;
  Map<String, dynamic>? _dashboard;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await _api.getStudentDashboard();
      if (mounted) setState(() => _dashboard = data);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Color _bandColor(String band) {
    if (band == 'CRITICAL') return const Color(0xFFDC2626);
    if (band == 'WARNING') return const Color(0xFFD97706);
    return const Color(0xFF16A34A);
  }

  @override
  Widget build(BuildContext context) {
    final overall = (_dashboard?['overall_percentage'] ?? 0.0).toDouble();
    final subjects = (_dashboard?['subjects'] as List<dynamic>?) ?? [];

    return Scaffold(
      appBar: AppBar(title: Text('Welcome, ${widget.studentName}')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text('Error: $_error'))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(20),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text('Overall Attendance', style: TextStyle(fontSize: 14, color: Colors.grey)),
                              const SizedBox(height: 8),
                              Text('${overall.toStringAsFixed(1)}%',
                                  style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 16),
                      const Text('Subjects', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
                      const SizedBox(height: 8),
                      ...subjects.map((s) {
                        final band = (s['band'] ?? 'NORMAL') as String;
                        final pct = (s['percentage'] ?? 0.0).toDouble();
                        return Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: ListTile(
                            title: Text('${s['subject_name']} (${s['subject_code']})'),
                            subtitle: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const SizedBox(height: 6),
                                LinearProgressIndicator(value: pct / 100.0, color: _bandColor(band)),
                                const SizedBox(height: 4),
                                Text('${s['present_classes']} / ${s['total_conducted']} classes • $band'),
                              ],
                            ),
                            trailing: Text('${pct.toStringAsFixed(1)}%',
                                style: TextStyle(fontWeight: FontWeight.bold, color: _bandColor(band))),
                          ),
                        );
                      }),
                    ],
                  ),
                ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _navIndex,
        onDestinationSelected: (i) => setState(() => _navIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.book_outlined), label: 'Subjects'),
          NavigationDestination(icon: Icon(Icons.history), label: 'History'),
          NavigationDestination(icon: Icon(Icons.notifications_outlined), label: 'Alerts'),
          NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
        ],
      ),
    );
  }
}
