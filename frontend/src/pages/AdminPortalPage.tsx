import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { NumberInput } from '@astryxdesign/core/NumberInput';
import { Selector } from '@astryxdesign/core/Selector';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Tab, TabList } from '@astryxdesign/core/TabList';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextInput } from '@astryxdesign/core/TextInput';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { ShieldCheck } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import type { RecruiterProfile, StudentProfile, User } from '@/types';

export function AdminPortalPage() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [tab, setTab] = useState('students');
  const [search, setSearch] = useState('');
  const [deptFilter, setDeptFilter] = useState<string | null>(null);
  const [editingStudent, setEditingStudent] = useState<StudentProfile | null>(null);
  const [verRoll, setVerRoll] = useState('');
  const [verDept, setVerDept] = useState('');
  const [verGradYear, setVerGradYear] = useState(2026);
  const [verCgpa, setVerCgpa] = useState(0);
  const [verBacklogs, setVerBacklogs] = useState(0);
  const [verTenth, setVerTenth] = useState(0);
  const [verTwelfth, setVerTwelfth] = useState(0);
  const [verStatus, setVerStatus] = useState<string | null>('VERIFIED');

  const {
    data: students = [],
    isLoading: loadingStudents,
    isError: errStudents,
    error: studentsErr,
    refetch: refetchStudents,
  } = useQuery({
    queryKey: ['admin-students', search, deptFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (search) params.set('q', search);
      if (deptFilter) params.set('department', deptFilter);
      return unwrapResults<StudentProfile>((await api.get(`/auth/students/?${params.toString()}`)).data);
    },
  });

  const {
    data: recruiters = [],
    isLoading: loadingRecruiters,
    isError: errRecruiters,
    error: recruitersErr,
    refetch: refetchRecruiters,
  } = useQuery({
    queryKey: ['admin-recruiters'],
    queryFn: async () => unwrapResults<RecruiterProfile>((await api.get('/auth/recruiters/')).data),
  });

  const {
    data: users = [],
    isLoading: loadingUsers,
    isError: errUsers,
    error: usersErr,
    refetch: refetchUsers,
  } = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => unwrapResults<User>((await api.get('/auth/users/')).data),
  });

  const toggleRecruiterApproval = useMutation({
    mutationFn: async (rec: RecruiterProfile) =>
      api.post(`/auth/recruiters/${rec.id}/approve/`, { is_approved: !rec.is_approved }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-recruiters'] });
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast({ body: 'Recruiter approval & account status updated.', uniqueID: 'rec-app' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Could not update recruiter approval.'),
        uniqueID: 'rec-app-err',
      });
    },
  });

  const verifyStudentMutation = useMutation({
    mutationFn: async () => {
      if (!editingStudent) return;
      return api.post(`/auth/students/${editingStudent.id}/verify_academic/`, {
        roll_number: verRoll.trim(),
        department: verDept.trim(),
        graduation_year: verGradYear,
        cgpa: verCgpa,
        backlogs: verBacklogs,
        tenth_percentage: verTenth,
        twelfth_percentage: verTwelfth,
        academic_verification_status: verStatus || 'VERIFIED',
        is_academic_verified: verStatus === 'VERIFIED',
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-students'] });
      setEditingStudent(null);
      toast({ body: 'Student academic records updated and verified.', uniqueID: 'stu-ver-ok' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to verify academic records.'),
        uniqueID: 'stu-ver-err',
      });
    },
  });

  const openVerifyModal = (student: StudentProfile) => {
    setEditingStudent(student);
    const isPending = student.roll_number.startsWith('PENDING-');
    setVerRoll(isPending ? student.requested_roll_number || '' : student.roll_number);
    setVerDept(student.department || student.requested_department || 'MCA');
    setVerGradYear(student.graduation_year || student.requested_graduation_year || 2026);
    setVerCgpa(Number(student.cgpa || 0));
    setVerBacklogs(student.backlogs || 0);
    setVerTenth(Number(student.tenth_percentage || 0));
    setVerTwelfth(Number(student.twelfth_percentage || 0));
    setVerStatus(
      student.academic_verification_status === 'PENDING'
        ? 'VERIFIED'
        : student.academic_verification_status,
    );
  };

  const closeVerifyModal = () => {
    if (verifyStudentMutation.isPending) return;
    setEditingStudent(null);
  };

  const studentColumns: TableColumn<StudentProfile>[] = [
    { key: 'roll_number', header: 'Roll No', width: pixel(120) },
    {
      key: 'user',
      header: 'Student Name',
      width: proportional(1.4),
      renderCell: row => row.user.full_name,
    },
    {
      key: 'department',
      header: 'Dept',
      width: pixel(80),
      renderCell: row => row.department || '—',
    },
    { key: 'cgpa', header: 'CGPA', width: pixel(75) },
    {
      key: 'academic_verification_status',
      header: 'Academic',
      width: pixel(135),
      renderCell: row => (
        <Token
          label={row.is_academic_verified ? 'Verified' : row.academic_verification_status}
          size="sm"
        />
      ),
    },
    {
      key: 'placement_status',
      header: 'Placement',
      width: pixel(120),
      renderCell: row => <Token label={row.placement_status} size="sm" />,
    },
    {
      key: 'id',
      header: 'Action',
      width: pixel(120),
      renderCell: row => (
        <Button
          label={row.is_academic_verified ? 'Edit' : 'Verify'}
          size="sm"
          variant="secondary"
          onClick={() => openVerifyModal(row)}
        />
      ),
    },
  ];

  const recruiterColumns: TableColumn<RecruiterProfile>[] = [
    {
      key: 'user',
      header: 'Recruiter',
      width: proportional(1.4),
      renderCell: row => row.user.full_name,
    },
    { key: 'company_name', header: 'Company', width: proportional(1.2) },
    { key: 'designation', header: 'Designation', width: proportional(1.2) },
    {
      key: 'is_approved',
      header: 'Approval',
      width: pixel(110),
      renderCell: row => <Token label={row.is_approved ? 'Approved' : 'Pending'} size="sm" />,
    },
    {
      key: 'id',
      header: 'Action',
      width: pixel(120),
      renderCell: row => (
        <Button
          label={row.is_approved ? 'Revoke' : 'Approve'}
          size="sm"
          variant="secondary"
          isLoading={
            toggleRecruiterApproval.isPending &&
            toggleRecruiterApproval.variables?.id === row.id
          }
          isDisabled={toggleRecruiterApproval.isPending}
          onClick={() => toggleRecruiterApproval.mutate(row)}
        />
      ),
    },
  ];

  const userColumns: TableColumn<User>[] = [
    { key: 'full_name', header: 'Name', width: proportional(1.4) },
    { key: 'email', header: 'Email', width: proportional(1.6) },
    {
      key: 'role',
      header: 'Role',
      width: pixel(160),
      renderCell: row => <Token label={row.role} size="sm" />,
    },
    {
      key: 'is_active',
      header: 'Active',
      width: pixel(90),
      renderCell: row => (row.is_active ? 'Yes' : 'No'),
    },
  ];

  const hasStudentFilters = Boolean(search || deptFilter);

  return (
    <VStack gap={5}>
      <VStack gap={1}>
        <HStack gap={2} vAlign="center">
          <Icon icon={ShieldCheck} size="md" />
          <Heading level={2}>Admin &amp; Placement Officer Directory</Heading>
        </HStack>
        <Text type="supporting" color="secondary">
          Manage student placement cohorts, verify recruiters, and audit user access roles
        </Text>
      </VStack>

      <TabList value={tab} onChange={setTab}>
        <Tab label={`Students (${students.length})`} value="students" />
        <Tab label={`Recruiters (${recruiters.length})`} value="recruiters" />
        <Tab label={`System Users (${users.length})`} value="users" />
      </TabList>

      {tab === 'students' && (
        <VStack gap={4}>
          {errStudents && (
            <Banner
              status="error"
              role="alert"
              title="Unable to load students"
              description={extractApiError(studentsErr, 'Failed to fetch student directory.')}
              endContent={
                <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchStudents()} />
              }
            />
          )}
          <Card padding={4}>
            <Grid columns={{ minWidth: 200, max: 2, repeat: 'fit' }} gap={3}>
              <TextInput
                label="Search students"
                value={search}
                onChange={setSearch}
                placeholder="Name or Roll No..."
                hasClear
              />
              <Selector
                label="Department"
                value={deptFilter}
                onChange={setDeptFilter}
                hasClear
                options={[
                  { value: 'MCA', label: 'MCA' },
                  { value: 'CSE', label: 'CSE' },
                  { value: 'IT', label: 'IT' },
                ]}
              />
            </Grid>
          </Card>
          <Card padding={4}>
            {loadingStudents ? (
              <Center padding={6}>
                <Spinner size="md" label="Loading students..." />
              </Center>
            ) : students.length === 0 ? (
              <EmptyState
                icon={<Icon icon={ShieldCheck} size="lg" />}
                title="No student records found"
                description={
                  hasStudentFilters
                    ? 'Try clearing your search or department filter.'
                    : 'Registered students will appear here for academic verification.'
                }
                actions={
                  hasStudentFilters ? (
                    <Button
                      label="Clear Filters"
                      variant="secondary"
                      onClick={() => {
                        setSearch('');
                        setDeptFilter(null);
                      }}
                    />
                  ) : undefined
                }
              />
            ) : (
              <Table<StudentProfile> data={students} columns={studentColumns} idKey="id" isStriped />
            )}
          </Card>
        </VStack>
      )}

      {tab === 'recruiters' && (
        <VStack gap={4}>
          {errRecruiters && (
            <Banner
              status="error"
              role="alert"
              title="Unable to load recruiters"
              description={extractApiError(recruitersErr, 'Failed to fetch recruiter directory.')}
              endContent={
                <Button
                  label="Retry"
                  variant="ghost"
                  size="sm"
                  onClick={() => refetchRecruiters()}
                />
              }
            />
          )}
          <Card padding={4}>
            {loadingRecruiters ? (
              <Center padding={6}>
                <Spinner size="md" label="Loading recruiters..." />
              </Center>
            ) : recruiters.length === 0 ? (
              <EmptyState
                icon={<Icon icon={ShieldCheck} size="lg" />}
                title="No recruiter accounts yet"
                description="Company recruiters registering for campus hiring will appear here for approval."
              />
            ) : (
              <Table<RecruiterProfile> data={recruiters} columns={recruiterColumns} idKey="id" isStriped />
            )}
          </Card>
        </VStack>
      )}

      {tab === 'users' && (
        <VStack gap={4}>
          {errUsers && (
            <Banner
              status="error"
              role="alert"
              title="Unable to load system users"
              description={extractApiError(usersErr, 'Failed to fetch system user accounts.')}
              endContent={
                <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchUsers()} />
              }
            />
          )}
          <Card padding={4}>
            {loadingUsers ? (
              <Center padding={6}>
                <Spinner size="md" label="Loading users..." />
              </Center>
            ) : users.length === 0 ? (
              <EmptyState
                icon={<Icon icon={ShieldCheck} size="lg" />}
                title="No system users found"
                description="System user accounts will appear here."
              />
            ) : (
              <Table<User> data={users} columns={userColumns} idKey="id" isStriped />
            )}
          </Card>
        </VStack>
      )}

      <Dialog
        isOpen={Boolean(editingStudent)}
        onOpenChange={open => !open && closeVerifyModal()}
        width={520}
        purpose="form"
      >
        <DialogHeader
          title={
            editingStudent
              ? `Verify Academic Record: ${editingStudent.user.full_name}`
              : 'Verify Academic Record'
          }
          onOpenChange={open => !open && closeVerifyModal()}
          hasDivider
        />
        <VStack gap={3} padding={4}>
          {editingStudent && (
            <Text type="supporting" color="secondary">
              Student Requested — Roll: {editingStudent.requested_roll_number || 'None'} · Dept:{' '}
              {editingStudent.requested_department || 'None'} · Grad Year:{' '}
              {editingStudent.requested_graduation_year ?? 'None'}
            </Text>
          )}
          <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
            <TextInput label="Official Roll Number" value={verRoll} onChange={setVerRoll} isRequired />
            <TextInput label="Official Department" value={verDept} onChange={setVerDept} isRequired />
          </Grid>
          <Grid columns={{ minWidth: 140, max: 3, repeat: 'fit' }} gap={3}>
            <NumberInput
              label="Graduation Year"
              value={verGradYear}
              onChange={setVerGradYear}
              min={2020}
              max={2035}
              isIntegerOnly
            />
            <NumberInput
              label="Official CGPA"
              value={verCgpa}
              onChange={setVerCgpa}
              min={0}
              max={10}
              step={0.1}
            />
            <NumberInput
              label="Backlogs"
              value={verBacklogs}
              onChange={setVerBacklogs}
              min={0}
              max={50}
              isIntegerOnly
            />
          </Grid>
          <Grid columns={{ minWidth: 140, max: 3, repeat: 'fit' }} gap={3}>
            <NumberInput
              label="10th %"
              value={verTenth}
              onChange={setVerTenth}
              min={0}
              max={100}
              step={0.5}
            />
            <NumberInput
              label="12th %"
              value={verTwelfth}
              onChange={setVerTwelfth}
              min={0}
              max={100}
              step={0.5}
            />
            <Selector
              label="Verification"
              value={verStatus}
              onChange={setVerStatus}
              hasClear
              options={[
                { value: 'VERIFIED', label: 'Verified' },
                { value: 'PENDING', label: 'Pending' },
                { value: 'REJECTED', label: 'Needs Correction' },
              ]}
            />
          </Grid>
          <HStack hAlign="end" gap={2} wrap="wrap">
            <Button
              label="Cancel"
              variant="secondary"
              isDisabled={verifyStudentMutation.isPending}
              onClick={closeVerifyModal}
            />
            <Button
              label="Save & Update"
              variant="primary"
              isLoading={verifyStudentMutation.isPending}
              isDisabled={
                !verRoll.trim() ||
                !verDept.trim() ||
                !verStatus ||
                verifyStudentMutation.isPending
              }
              onClick={() => verifyStudentMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}
