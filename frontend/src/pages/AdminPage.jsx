import React, { useCallback, useEffect, useState } from 'react';
import { Database, Lock, ShieldAlert, Unlock, UserPlus } from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import { TableSkeleton } from '../components/UI/Skeleton';
import { useToast } from '../components/UI/Toast';
import api from '../services/api';
import { GRADE_LEVELS, formatDateTimeVN } from '../constants/stemConstants';

export default function AdminPage() {
  const { showToast } = useToast();
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const [newUser, setNewUser] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    role: 'TEACHER',
    grade_level: 10,
  });

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    try {
      const [uRes, lRes] = await Promise.all([
        api.get('/admin/users'),
        api.get('/admin/audit-logs'),
      ]);
      setUsers(uRes.data);
      setLogs(lRes.data);
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không tải được dữ liệu quản trị.', 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleBackupDB = async () => {
    try {
      const res = await api.get('/admin/backup', { responseType: 'blob' });
      const url = window.URL.createObjectURL(
        new Blob([res.data], { type: 'application/json' })
      );
      const a = document.createElement('a');
      a.href = url;
      a.setAttribute(
        'download',
        `stem_eduai_backup_${new Date().toISOString().slice(0, 10)}.json`
      );
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      showToast('Đã sao lưu toàn bộ CSDL 3NF kèm bảng mở rộng v2 thành công.');
      loadAdminData();
    } catch {
      showToast('Không thể sao lưu cơ sở dữ liệu.', 'error');
    }
  };

  const toggleStatus = async (u) => {
    const nextStatus = u.status === 'ACTIVE' ? 'LOCKED' : 'ACTIVE';
    try {
      await api.patch(`/admin/users/${u.user_id}/status`, { status: nextStatus });
      showToast(`Đã chuyển trạng thái tài khoản ${u.username} sang ${nextStatus}.`);
      loadAdminData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể cập nhật trạng thái.', 'error');
    }
  };

  const changeRole = async (u, role) => {
    try {
      await api.patch(`/admin/users/${u.user_id}/role`, { role });
      showToast(`Đã cập nhật vai trò ${u.username} thành ${role}.`);
      loadAdminData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Không thể đổi vai trò.', 'error');
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/users', {
        ...newUser,
        grade_level: newUser.role === 'STUDENT' ? Number(newUser.grade_level || 10) : null,
      });
      setNewUser({
        username: '',
        email: '',
        password: '',
        full_name: '',
        role: 'TEACHER',
        grade_level: 10,
      });
      showToast('Đã tạo tài khoản người dùng mới.');
      loadAdminData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Lỗi khi tạo tài khoản.', 'error');
    }
  };

  const inputCls =
    'border border-borderline rounded-lg px-3 py-2 text-[13px] bg-subtle focus:bg-surface text-ink placeholder:text-ink-muted';

  return (
    <AppShell
      title="Quản trị Tài khoản RBAC, Sao lưu CSDL & Nhật ký Bảo mật"
      subtitle="Phân quyền người dùng 3 vai trò, sao lưu dữ liệu JSON và theo dõi nhật ký truy vết hệ thống"
      actions={
        <button
          type="button"
          onClick={handleBackupDB}
          className="inline-flex items-center gap-1.5 bg-accent-solid hover:bg-accent-solidhover text-white text-[12px] font-semibold px-3.5 py-1.5 rounded-lg transition duration-150"
        >
          <Database size={14} strokeWidth={1.75} />
          <span>Sao lưu CSDL (JSON)</span>
        </button>
      }
    >
      {/* Form cấp tài khoản Giáo viên / Học sinh / Admin */}
      <form
        onSubmit={handleCreateUser}
        className="bg-surface rounded-lg border border-borderline p-4 mb-5 space-y-3"
      >
        <h2 className="font-heading text-[14.5px] font-bold text-primary flex items-center gap-1.5">
          <UserPlus size={16} strokeWidth={1.75} />
          <span>Cấp tài khoản người dùng mới</span>
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-6 gap-2.5">
          <input
            required
            placeholder="Họ và tên *"
            value={newUser.full_name}
            onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })}
            className={inputCls}
          />
          <input
            required
            minLength={3}
            placeholder="Tên đăng nhập *"
            value={newUser.username}
            onChange={(e) => setNewUser({ ...newUser, username: e.target.value })}
            className={inputCls}
          />
          <input
            required
            type="email"
            placeholder="Địa chỉ Email *"
            value={newUser.email}
            onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
            className={inputCls}
          />
          <input
            required
            type="password"
            minLength={6}
            placeholder="Mật khẩu (≥6 ký tự) *"
            value={newUser.password}
            onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
            className={inputCls}
          />
          <div className="flex gap-1.5">
            <select
              aria-label="Vai trò"
              value={newUser.role}
              onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
              className="flex-1 border border-borderline rounded-lg px-2.5 py-2 text-[12.5px] bg-subtle text-ink"
            >
              <option value="TEACHER">TEACHER</option>
              <option value="STUDENT">STUDENT</option>
              <option value="ADMIN">ADMIN</option>
            </select>
            {newUser.role === 'STUDENT' && (
              <select
                aria-label="Khối lớp"
                value={newUser.grade_level}
                onChange={(e) => setNewUser({ ...newUser, grade_level: e.target.value })}
                className="w-20 border border-borderline rounded-lg px-2 py-2 text-[12.5px] bg-subtle text-ink"
              >
                {GRADE_LEVELS.map((g) => (
                  <option key={g} value={g}>
                    Lớp {g}
                  </option>
                ))}
              </select>
            )}
          </div>
          <button
            type="submit"
            className="bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold rounded-lg py-2 px-4 transition duration-150"
          >
            Tạo tài khoản
          </button>
        </div>
      </form>

      {loading ? (
        <TableSkeleton rows={6} cols={6} />
      ) : (
        <>
          {/* Bảng quản lý người dùng RBAC */}
          <section className="bg-surface rounded-lg border border-borderline overflow-hidden mb-5">
            <div className="bg-primary-solid text-white px-4 py-3 text-[12.5px] font-bold uppercase tracking-wide">
              Danh sách tài khoản & Phân quyền RBAC ({users.length} tài khoản)
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-[13px] text-left">
                <thead className="bg-subtle border-b border-borderline text-[11px] uppercase text-ink-secondary">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Username</th>
                    <th className="px-4 py-3">Họ tên</th>
                    <th className="px-4 py-3">Email</th>
                    <th className="px-4 py-3">Vai trò</th>
                    <th className="px-4 py-3">Trạng thái</th>
                    <th className="px-4 py-3 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-borderline text-ink">
                  {users.map((u) => (
                    <tr key={u.user_id} className="hover:bg-subtle/60">
                      <td className="px-4 py-2.5 tabular-nums text-ink-muted">#{u.user_id}</td>
                      <td className="px-4 py-2.5 font-mono text-[12px]">{u.username}</td>
                      <td className="px-4 py-2.5 font-semibold text-ink">{u.full_name}</td>
                      <td className="px-4 py-2.5 text-[12.5px] text-ink-secondary">{u.email}</td>
                      <td className="px-4 py-2.5">
                        <select
                          aria-label={`Đổi vai trò ${u.username}`}
                          value={u.role}
                          onChange={(e) => changeRole(u, e.target.value)}
                          className="border border-borderline rounded-lg px-2.5 py-1 text-[12px] font-semibold bg-subtle text-ink"
                        >
                          <option value="STUDENT">STUDENT</option>
                          <option value="TEACHER">TEACHER</option>
                          <option value="ADMIN">ADMIN</option>
                        </select>
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${
                            u.status === 'ACTIVE'
                              ? 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800'
                              : 'bg-danger-soft text-danger border-red-300 dark:border-red-800'
                          }`}
                        >
                          {u.status}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => toggleStatus(u)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-primary"
                        >
                          {u.status === 'ACTIVE' ? (
                            <>
                              <Lock size={13} strokeWidth={1.75} />
                              <span>Khóa TK</span>
                            </>
                          ) : (
                            <>
                              <Unlock size={13} strokeWidth={1.75} />
                              <span>Mở khóa</span>
                            </>
                          )}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Nhật ký truy vết bảo mật audit_logs */}
          <section className="bg-surface rounded-lg border border-borderline p-4">
            <div className="flex items-center gap-2 mb-3">
              <ShieldAlert size={17} strokeWidth={1.75} className="text-primary" />
              <h2 className="font-heading text-[14.5px] font-bold text-primary">
                Nhật ký truy vết bảo mật & hệ thống (audit_logs)
              </h2>
            </div>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {logs.map((log) => {
                const isBlocked = log.action_type.includes('BLOCK');
                return (
                  <div
                    key={log.log_id}
                    className={`p-2.5 rounded-lg border text-[12.5px] flex flex-wrap items-center justify-between gap-2 ${
                      isBlocked
                        ? 'bg-danger-soft border-red-300 dark:border-red-800 text-danger'
                        : 'bg-subtle/60 border-borderline text-ink'
                    }`}
                  >
                    <div>
                      <b className="font-mono text-[11.5px]">[{log.action_type}]</b>{' '}
                      <span>{log.details}</span>
                    </div>
                    <span className="text-[11.5px] text-ink-muted tabular-nums shrink-0">
                      {formatDateTimeVN(log.created_at)}
                    </span>
                  </div>
                );
              })}
            </div>
          </section>
        </>
      )}
    </AppShell>
  );
}
