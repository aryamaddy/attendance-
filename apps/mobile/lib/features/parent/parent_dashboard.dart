import 'package:flutter/material.dart';

class ParentDashboard extends StatelessWidget {
  final String parentName;
  const ParentDashboard({super.key, required this.parentName});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Parent Portal • $parentName')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: const [
          Card(
            child: ListTile(
              leading: Icon(Icons.family_restroom, color: Color(0xFF0D9488)),
              title: Text('Linked Student Attendance'),
              subtitle: Text('View subject-wise attendance, critical warnings, and weekly summaries'),
            ),
          ),
        ],
      ),
    );
  }
}
