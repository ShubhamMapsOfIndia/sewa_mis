import { Admin, Resource, List, Datagrid, TextField, EmailField,
         BooleanField, DateField, Edit, SimpleForm, TextInput,
         SelectInput, Create, required, useNotify, useRedirect,
         Show, SimpleShowLayout, DeleteButton, EditButton,
         TopToolbar, CreateButton, ExportButton, BooleanInput,
         NumberField, NumberInput, ReferenceInput, ReferenceField,
         useRecordContext, Toolbar, SaveButton, FunctionField,
         Dashboard as RaDashboard } from 'react-admin'
import { fetchUtils } from 'react-admin'
import jsonServerProvider from 'ra-data-json-server'
import { useState, useEffect } from 'react'

const API_URL = 'http://localhost:8000'

// ── Auth Provider ──────────────────────────────────────────────────────────────
const authProvider = {
  login: async ({ username, password }) => {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('password', password)
    const res = await fetch(`${API_URL}/token`, { method: 'POST', body: formData })
    if (!res.ok) throw new Error('Invalid credentials')
    const data = await res.json()
    if (data.role !== 'admin') throw new Error('Admin access required')
    localStorage.setItem('token',     data.access_token)
    localStorage.setItem('role',      data.role)
    localStorage.setItem('full_name', data.full_name)
    return Promise.resolve()
  },
  logout: () => {
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    localStorage.removeItem('full_name')
    return Promise.resolve()
  },
  checkAuth: () =>
    localStorage.getItem('token') ? Promise.resolve() : Promise.reject(),
  checkError: (error) => {
    if (error.status === 401 || error.status === 403) {
      localStorage.removeItem('token')
      return Promise.reject()
    }
    return Promise.resolve()
  },
  getPermissions: () => Promise.resolve(localStorage.getItem('role')),
  getIdentity: () => Promise.resolve({
    id: 'admin',
    fullName: localStorage.getItem('full_name') || 'Admin',
  }),
}

// ── Data Provider ──────────────────────────────────────────────────────────────
const httpClient = (url, options = {}) => {
  const token = localStorage.getItem('token')
  const headers = new Headers({ Accept: 'application/json' })
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return fetchUtils.fetchJson(url, { ...options, headers })
}

// Custom data provider mapping React Admin CRUD to FastAPI endpoints
const dataProvider = {
  getList: async (resource, params) => {
    const url = `${API_URL}/${resource}`
    const { json } = await httpClient(url)
    const data = Array.isArray(json) ? json : json.items || []
    return { data: data.map(item => ({ ...item, id: item.id })), total: data.length }
  },
  getOne: async (resource, params) => {
    const { json } = await httpClient(`${API_URL}/${resource}/${params.id}`)
    return { data: { ...json, id: json.id } }
  },
  getMany: async (resource, params) => {
    const url = `${API_URL}/${resource}`
    const { json } = await httpClient(url)
    const data = Array.isArray(json) ? json : []
    return { data: data.filter(item => params.ids.includes(item.id)) }
  },
  getManyReference: async (resource, params) => {
    const url = `${API_URL}/${resource}?${params.target}=${params.id}`
    const { json } = await httpClient(url)
    const data = Array.isArray(json) ? json : []
    return { data, total: data.length }
  },
  create: async (resource, params) => {
    const { json } = await httpClient(`${API_URL}/${resource}`, {
      method: 'POST',
      body: JSON.stringify(params.data),
    })
    return { data: { ...json, id: json.id } }
  },
  update: async (resource, params) => {
    const { json } = await httpClient(`${API_URL}/${resource}/${params.id}`, {
      method: 'PUT',
      body: JSON.stringify(params.data),
    })
    return { data: { ...json, id: json.id } }
  },
  delete: async (resource, params) => {
    await httpClient(`${API_URL}/${resource}/${params.id}`, { method: 'DELETE' })
    return { data: { id: params.id } }
  },
  deleteMany: async (resource, params) => {
    await Promise.all(params.ids.map(id =>
      httpClient(`${API_URL}/${resource}/${id}`, { method: 'DELETE' })
    ))
    return { data: params.ids }
  },
}

// ── Dashboard ──────────────────────────────────────────────────────────────────
const DashboardPage = () => {
  const [summary, setSummary] = useState(null)
  const [att,     setAtt]     = useState(null)

  useEffect(() => {
    const token = localStorage.getItem('token')
    const headers = { Authorization: `Bearer ${token}` }
    fetch(`${API_URL}/dashboard/summary`, { headers })
      .then(r => r.json()).then(setSummary)
    fetch(`${API_URL}/dashboard/attendance-today`, { headers })
      .then(r => r.json()).then(setAtt)
  }, [])

  const card = (label, value, color, emoji) => (
    <div style={{
      background: '#fff', border: `2px solid ${color}`,
      borderRadius: 12, padding: '20px 28px', minWidth: 180,
      boxShadow: '0 2px 8px rgba(0,0,0,0.07)'
    }}>
      <div style={{ fontSize: 32 }}>{emoji}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color, marginTop: 4 }}>
        {value ?? '—'}
      </div>
      <div style={{ fontSize: 13, color: '#666', marginTop: 4 }}>{label}</div>
    </div>
  )

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ color: '#0F6E56', marginBottom: 8 }}>SEWA MIS — Operational Dashboard</h2>
      <p style={{ color: '#888', marginBottom: 24, fontSize: 13 }}>
        Admin panel — field and supervisory overview
      </p>

      <h3 style={{ color: '#444', marginBottom: 12 }}>System Overview</h3>
      <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 32 }}>
        {card('Total Creches',   summary?.total_creches,   '#0F6E56', '🏫')}
        {card('Total Children',  summary?.total_children,  '#185FA5', '👶')}
        {card('Active Children', summary?.active_children, '#534AB7', '✅')}
        {card('Active Users',    summary?.total_users,     '#854F0B', '👤')}
      </div>

      <h3 style={{ color: '#444', marginBottom: 12 }}>Today\'s Attendance</h3>
      <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 32 }}>
        {card('Present Today', att?.present, '#1D9E75', '📗')}
        {card('Absent Today',  att?.absent,  '#993C1D', '📕')}
        {card('Total Marked',  att?.total,   '#444',    '📋')}
      </div>

      <div style={{
        background: '#E1F5EE', border: '1px solid #1D9E75',
        borderRadius: 8, padding: '12px 16px', fontSize: 13, color: '#085041'
      }}>
        <b>Note:</b> This is the operational dashboard for admin and supervisory use.
        The Central MIS Dashboard built by SEWA connects via <code>/central-mis/summary</code> endpoint.
      </div>
    </div>
  )
}

// ── User Management ────────────────────────────────────────────────────────────
const roleChoices = [
  { id: 'admin',      name: 'Admin' },
  { id: 'supervisor', name: 'Supervisor' },
  { id: 'validator',  name: 'Validator' },
  { id: 'field',      name: 'Field Data Entry' },
]

const RoleBadge = () => {
  const record = useRecordContext()
  if (!record) return null
  const colors = {
    admin: '#534AB7', supervisor: '#0F6E56',
    validator: '#854F0B', field: '#185FA5'
  }
  return (
    <span style={{
      background: colors[record.role] || '#888',
      color: '#fff', padding: '2px 10px',
      borderRadius: 12, fontSize: 12, fontWeight: 600
    }}>
      {record.role}
    </span>
  )
}

const UserList = () => (
  <List>
    <Datagrid rowClick="edit" bulkActionButtons={false}>
      <TextField   source="id"        label="ID" />
      <TextField   source="username"  label="Username" />
      <TextField   source="full_name" label="Full Name" />
      <EmailField  source="email"     label="Email" />
      <RoleBadge   label="Role" />
      <TextField   source="creche"    label="Assigned Creche" />
      <BooleanField source="is_active" label="Active" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
)

const UserEdit = () => (
  <Edit>
    <SimpleForm toolbar={<Toolbar><SaveButton /></Toolbar>}>
      <TextInput   source="full_name" validate={required()} fullWidth />
      <TextInput   source="email"     validate={required()} fullWidth />
      <SelectInput source="role"      choices={roleChoices} validate={required()} />
      <TextInput   source="creche"    label="Assigned Creche" fullWidth />
      <BooleanInput source="is_active" label="Active" />
    </SimpleForm>
  </Edit>
)

const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput   source="username"  validate={required()} fullWidth />
      <TextInput   source="full_name" validate={required()} fullWidth />
      <TextInput   source="email"     validate={required()} fullWidth />
      <SelectInput source="role"      choices={roleChoices} validate={required()} />
      <TextInput   source="creche"    label="Assigned Creche (for field users)" fullWidth />
      <TextInput   source="password"  type="password" validate={required()} fullWidth
                   label="Temporary Password" />
    </SimpleForm>
  </Create>
)

// ── Creche Management ──────────────────────────────────────────────────────────
const CrecheList = () => (
  <List>
    <Datagrid rowClick="edit" bulkActionButtons={false}>
      <TextField    source="id"          label="ID" />
      <TextField    source="name"        label="Creche Name" />
      <TextField    source="location"    label="Location" />
      <TextField    source="worker_name" label="Assigned Worker" />
      <BooleanField source="is_active"   label="Active" />
      <DateField    source="created_at"  label="Created" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
)

const CrecheEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name"        validate={required()} fullWidth />
      <TextInput source="location"    validate={required()} fullWidth />
      <TextInput source="worker_name" validate={required()} fullWidth label="Assigned Worker" />
    </SimpleForm>
  </Edit>
)

const CrecheCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name"        validate={required()} fullWidth />
      <TextInput source="location"    validate={required()} fullWidth />
      <TextInput source="worker_name" validate={required()} fullWidth label="Assigned Worker" />
    </SimpleForm>
  </Create>
)

// ── Children Management ────────────────────────────────────────────────────────
const genderChoices = [{ id: 'Male', name: 'Male' }, { id: 'Female', name: 'Female' }]

const ChildList = () => (
  <List>
    <Datagrid rowClick="show" bulkActionButtons={false}>
      <TextField    source="id"        label="ID" />
      <TextField    source="name"      label="Child Name" />
      <NumberField  source="age"       label="Age" />
      <TextField    source="gender"    label="Gender" />
      <TextField    source="creche_id" label="Creche ID" />
      <BooleanField source="is_active" label="Active" />
      <EditButton />
    </Datagrid>
  </List>
)

const ChildCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput   source="name"      validate={required()} fullWidth />
      <NumberInput source="age"       validate={required()} />
      <SelectInput source="gender"    choices={genderChoices} validate={required()} />
      <NumberInput source="creche_id" validate={required()} label="Creche ID" />
    </SimpleForm>
  </Create>
)

// ── Attendance ─────────────────────────────────────────────────────────────────
const AttendanceList = () => (
  <List sort={{ field: 'date', order: 'DESC' }}>
    <Datagrid bulkActionButtons={false}>
      <TextField    source="id"        label="ID" />
      <TextField    source="child_id"  label="Child ID" />
      <TextField    source="creche_id" label="Creche ID" />
      <TextField    source="date"      label="Date" />
      <BooleanField source="present"   label="Present" />
    </Datagrid>
  </List>
)

// ── Main App ───────────────────────────────────────────────────────────────────
export default function App() {
  return (
    <Admin
      dataProvider={dataProvider}
      authProvider={authProvider}
      dashboard={DashboardPage}
      title="SEWA MIS Admin"
      loginPage={undefined}
    >
      <Resource
        name="users"
        list={UserList}
        edit={UserEdit}
        create={UserCreate}
        options={{ label: 'Users' }}
        recordRepresentation="full_name"
      />
      <Resource
        name="creches"
        list={CrecheList}
        edit={CrecheEdit}
        create={CrecheCreate}
        options={{ label: 'Creches' }}
        recordRepresentation="name"
      />
      <Resource
        name="children"
        list={ChildList}
        create={ChildCreate}
        options={{ label: 'Children' }}
        recordRepresentation="name"
      />
      <Resource
        name="attendance"
        list={AttendanceList}
        options={{ label: 'Attendance' }}
      />
    </Admin>
  )
}
