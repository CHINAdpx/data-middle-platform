// 角色权限工具：从 localStorage 读取当前用户角色，提供读写权限判断

function getRole() {
  try {
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    return user.role || ''
  } catch {
    return ''
  }
}

// 是否拥有写权限（管理员 / 超级管理员）
export function canWrite() {
  const role = getRole()
  return role === 'admin' || role === 'super_admin'
}

// 是否超级管理员
export function isSuperAdmin() {
  return getRole() === 'super_admin'
}
