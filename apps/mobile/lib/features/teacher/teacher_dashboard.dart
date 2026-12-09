import 'package:flutter/material.dart';
import '../../core/offline_sync.dart';

class TeacherDashboard extends StatefulWidget {
  final String teacherName;
  const TeacherDashboard({super.key, required this.teacherName});

  @override
  State<TeacherDashboard> createState() => _TeacherDashboardState();
}

class _TeacherDashboardState extends State<TeacherDashboard> {
  final _syncQueue = OfflineAttendanceQueue();
  int _navIndex = 0;

  Future<void> _syncNow() async {
    final count = await _syncQueue.syncPending();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Synced $count pending attendance session(s)')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Prof. ${widget.teacherName}'),
        actions: [
          IconButton(icon: const Icon(Icons.sync), onPressed: _syncNow, tooltip: 'Sync Offline Sessions'),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: const [
          Card(
            child: ListTile(
              leading: Icon(Icons.schedule, color: Color(0xFF1E40AF)),
              title: Text("Today's Timetable"),
              subtitle: Text('Select an assigned lecture to mark attendance'),
            ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _navIndex,
        onDestinationSelected: (i) => setState(() => _navIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.class_outlined), label: 'My Classes'),
          NavigationDestination(icon: Icon(Icons.fact_check_outlined), label: 'Attendance'),
          NavigationDestination(icon: Icon(Icons.analytics_outlined), label: 'Reports'),
          NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
        ],
      ),
    );
  }
}
