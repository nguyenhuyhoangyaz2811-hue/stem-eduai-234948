import React, { useEffect, useState } from 'react';
import { Database } from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import api from '../services/api';

export default function AdminPage() {
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [msg, setMsg] = useState('');
  const [newUser, setNewUser] = useState({
    username: '', email: '', password: '', full_name: '', role: 'TEACHER', grade_level: '',
  });

  const loadAdminData = async () => {
    const [uRes, lRes] = await Promise.all([api.get('/admin/users'), api.get('/admin/audit-logs')]);
    setUsers(uRes.data);
    setLogs(lRes.data);
  };

  useEffect(() => { loadAdminData(); }, []);

  const handleBackupDB = async () => {
    try {
      const res = await api.get('/admin/backup', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/json' }));
      const a = document.createElement('a');
      a.href = url;
      a.setAttribute('download', `stem_eduai_backup_${new Date().toISOString().slice(0, 10)}.json`);
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setMsg('Đã sao lưu toàn bộ 11 bảng CSDL 3NF thành công (có ghi nhận vào audit_logs).');
      loadAdminData();
    } catch {
      setMsg('Lỗi khi sao lưu cơ sở dữ liệu.');
    }
  };

  const toggleStatus = async (u) => {
    const nextStatus = u.status === 'ACTIVE' ? 'LOCKED' : 'ACTIVE';
    try {
      await api.patch(`/admin/users/${u.user_id}/status`, { status: nextStatus });
      setMsg(`Đã chuyển trạng thái ${u.username} sang ${nextStatus}.`);
      loadAdminData();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Không thể cập nhật trạng thái.');
    }
  };

  const changeRole = async (u, role) => {
    try {
      await api.patch(`/admin/users/${u.user_id}/role`, { role });
      setMsg(`Đã phân quyền ${u.username} thành ${role}.`);
      loadAdminData();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Không thể đổi vai trò.');
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/users', {
        ...newUser,
        grade_level: newUser.role === 'STUDENT' ? Number(newUser.grade_level || 10) : null,
      });
      setNewUser({ username: '', email: '', password: '', full_name: '', role: 'TEACHER', grade_level: '' });
      setMsg('Đã tạo tài khoản mới thành công.');
      loadAdminData();
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Lỗi tạo tài khoản.');
    }
  };

  return (
    <AppShell title="UI-06: Quản trị Tài khoản RBAC, Nhật ký truy vết & Sao lưu CSDL (FR-02, FR-14)">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <p className="text-xs text-slate-600">
          Khu vực dành riêng cho vai trò <b>ADMIN</b> — mọi thao tác phân quyền & sao lưu đều ghi vết tự động.
        </p>
        <button
          onClick={handleBackupDB}
          className="inline-flex items-center gap-2 bg-[#0F766E] hover:bg-teal-800 text-white text-xs font-semibold px-4 py-2 rounded-lg shadow-sm"
        >
          <Database size={15} /> Sao lưu CSDL (Backup JSON 11 bảng)
        </button>
      </div>

      {msg && <div className="mb-4 p-3 rounded-lg bg-sky-50 border border-sky-200 text-xs font-semibold text-[#1F4E79]">{msg}</div>}

      <form onSubmit={handleCreateUser} className="bg-white rounded-xl border border-slate-200 p-5 mb-6 grid grid-cols-1 md:grid-cols-6 gap-3">
        <input required placeholder="Họ tên *" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} className="border rounded-lg px-3 py-2 text-xs" />
        <input required placeholder="Username *" value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} className="border rounded-lg px-3 py-2 text-xs" />
        <input required type="email" placeholder="Email *" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} className="border rounded-lg px-3 py-2 text-xs" />
        <input required type="password" minLength={6} placeholder="Mật khẩu *" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} className="border rounded-lg px-3 py-2 text-xs" />
        <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })} className="border rounded-lg px-3 py-2 text-xs">
          <option value="TEACHER">TEACHER</option>
          <option value="STUDENT">STUDENT</option>
          <option value="ADMIN">ADMIN</option>
        </select>
        <button className="bg-[#1F4E79] text-white text-xs font-semibold rounded-lg py-2">+ Tạo tài khoản</button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden mb-6">
        <div className="bg-[#1F4E79] text-white px-4 py-3 text-sm font-bold">
          QUẢN LÝ TÀI KHOẢN & PHÂN QUYỀN RBAC ({users.length} tài khoản)
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Username</th>
                <th className="px-4 py-3">Họ tên</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Vai trò</th>
                <th className="px-4 py-3">Trạng thái</th>
                <th className="px-4 py-3">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.user_id}>
                  <td className="px-4 py-2.5">{u.user_id}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">{u.username}</td>
                  <td className="px-4 py-2.5 font-medium">{u.full_name}</td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{u.email}</td>
                  <td className="px-4 py-2.5">
                    <select
                      value={u.role}
                      onChange={(e) => changeRole(u, e.target.value)}
                      className="border rounded px-2 py-1 text-xs font-semibold"
                    >
                      <option value="STUDENT">STUDENT</option>
                      <option value="TEACHER">TEACHER</option>
                      <option value="ADMIN">ADMIN</option>
                    </select>
                  </td>
                  <td className="px-4 py-2.5">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                      u.status === 'ACTIVE' ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'
                    }`}>
                      {u.status}
                    </span>
                  </td>
                  <td className="px-4 py-2.5">
                    <button
                      onClick={() => toggleStatus(u)}
                      className="text-xs font-semibold text-[#1F4E79] hover:underline"
                    >
                      {u.status === 'ACTIVE' ? 'Khóa TK' : 'Mở khóa'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <h3 className="text-sm font-bold text-[#1F4E79] mb-3">Nhật ký truy vết bảo mật (audit_logs)</h3>
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {logs.map((log) => (
            <div
              key={log.log_id}
              className={`p-2.5 rounded-lg border text-xs ${
                log.action_type.includes('BLOCK') ? 'bg-red-50 border-red-200 text-red-700' : 'bg-slate-50 border-slate-200 text-slate-700'
              }`}
            >
              <b>[{log.action_type}]</b> {log.details} <span className="text-slate-400">({log.created_at})</span>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
