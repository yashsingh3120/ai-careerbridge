import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Divider } from '@astryxdesign/core/Divider';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { NumberInput } from '@astryxdesign/core/NumberInput';
import { Selector } from '@astryxdesign/core/Selector';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Tab, TabList } from '@astryxdesign/core/TabList';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextInput } from '@astryxdesign/core/TextInput';
import { GraduationCap, ShieldCheck, Sparkles } from 'lucide-react';
import { extractApiError } from '@/api/client';
import { useAuth } from '@/context/AuthContext';

const DEMO_ACCOUNTS = [
  { label: 'Student (Aarav)', email: 'student@careerbridge.edu', pass: 'Student@123' },
  { label: 'Placement Officer', email: 'officer@careerbridge.edu', pass: 'Officer@123' },
  { label: 'Recruiter (Razorpay)', email: 'recruiter@careerbridge.edu', pass: 'Recruiter@123' },
  { label: 'Super Admin', email: 'admin@careerbridge.edu', pass: 'Admin@123' },
];

export function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState<string>('login');
  const [identifier, setIdentifier] = useState('student@careerbridge.edu');
  const [password, setPassword] = useState('Student@123');

  // Registration state
  const [regUsername, setRegUsername] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regFirstName, setRegFirstName] = useState('');
  const [regLastName, setRegLastName] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [regRole, setRegRole] = useState<string>('STUDENT');
  const [regRoll, setRegRoll] = useState('');
  const [regDept, setRegDept] = useState('');
  const [regGradYear, setRegGradYear] = useState<number>(2026);

  const [error, setError] = useState<string | null>(null);
  const [infoNotice, setInfoNotice] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (submitting) return;
    setError(null);
    setInfoNotice(null);
    setSubmitting(true);
    try {
      await login(identifier, password);
      navigate('/');
    } catch (err: unknown) {
      setError(
        extractApiError(
          err,
          'Sign-in failed. Verify your credentials and ensure the Django backend is running.',
        ),
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickLogin = async (email: string, pass: string) => {
    if (submitting) return;
    setIdentifier(email);
    setPassword(pass);
    setError(null);
    setInfoNotice(null);
    setSubmitting(true);
    try {
      await login(email, pass);
      navigate('/');
    } catch (err: unknown) {
      setError(
        extractApiError(
          err,
          `Could not sign in as ${email}. Check that backend is running and seeded.`,
        ),
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setError(null);
    setInfoNotice(null);
    setSubmitting(true);
    try {
      const result = await register({
        username: regUsername,
        email: regEmail,
        password: regPassword,
        first_name: regFirstName,
        last_name: regLastName,
        role: regRole || 'STUDENT',
        requested_roll_number: regRoll,
        requested_department: regDept,
        requested_graduation_year: regGradYear,
      });
      if (result.approvalPending) {
        setMode('login');
        setIdentifier(regEmail);
        setPassword('');
        setInfoNotice(
          result.detail ||
            'Recruiter account created. A Placement Officer or Super Admin must approve your account before signing in.',
        );
        return;
      }
      navigate('/');
    } catch (err: unknown) {
      setError(extractApiError(err, 'Registration failed. Please check all fields.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Center padding={4} minHeight="100dvh" role="main">
      <VStack gap={5} maxWidth={480} width="100%">
        <VStack gap={2} hAlign="center">
          <HStack gap={2} vAlign="center">
            <Icon icon={GraduationCap} size="lg" />
            <Heading level={2}>AI CareerBridge</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            MCA Placement &amp; AI Career Management System
          </Text>
        </VStack>

        <Card padding={6} width="100%">
          <VStack gap={4}>
            <TabList
              value={mode}
              onChange={nextMode => {
                setMode(nextMode);
                setError(null);
                setInfoNotice(null);
              }}
              layout="fill"
            >
              <Tab label="Sign In" value="login" />
              <Tab label="Create Account" value="register" />
            </TabList>

            {error && (
              <Banner status="error" role="alert" title="Authentication Error" description={error} />
            )}

            {infoNotice && (
              <Banner status="info" title="Approval Required" description={infoNotice} />
            )}

            {mode === 'login' ? (
              <form onSubmit={handleLogin}>
                <VStack gap={4}>
                  <TextInput
                    label="Email or Username"
                    value={identifier}
                    onChange={setIdentifier}
                    placeholder="student@careerbridge.edu"
                    isRequired
                  />
                  <TextInput
                    label="Password"
                    type="password"
                    value={password}
                    onChange={setPassword}
                    placeholder="Enter your password"
                    isRequired
                  />
                  <Button
                    label={submitting ? 'Signing in...' : 'Sign In'}
                    type="submit"
                    variant="primary"
                    width="100%"
                    isLoading={submitting}
                  />
                </VStack>
              </form>
            ) : (
              <form onSubmit={handleRegister}>
                <VStack gap={3}>
                  <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
                    <TextInput
                      label="First Name"
                      value={regFirstName}
                      onChange={setRegFirstName}
                      isRequired
                    />
                    <TextInput
                      label="Last Name"
                      value={regLastName}
                      onChange={setRegLastName}
                    />
                  </Grid>
                  <TextInput
                    label="Username"
                    value={regUsername}
                    onChange={setRegUsername}
                    isRequired
                  />
                  <TextInput
                    label="Email"
                    type="email"
                    value={regEmail}
                    onChange={setRegEmail}
                    isRequired
                  />
                  <Selector
                    label="Account Role"
                    value={regRole}
                    onChange={setRegRole}
                    options={[
                      { value: 'STUDENT', label: 'Student' },
                      { value: 'RECRUITER', label: 'Company Recruiter' },
                    ]}
                  />
                  {regRole === 'STUDENT' && (
                    <VStack gap={3}>
                      <Banner
                        status="info"
                        title="Academic Verification Required"
                        description="Any roll number, department, or graduation year entered here is stored as a request for Placement Cell verification. Official eligibility remains pending until verified."
                      />
                      <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
                        <TextInput
                          label="Requested Roll Number"
                          value={regRoll}
                          onChange={setRegRoll}
                          placeholder="e.g. MCA2026-042"
                          isOptional
                        />
                        <TextInput
                          label="Requested Department"
                          value={regDept}
                          onChange={setRegDept}
                          placeholder="e.g. MCA"
                          isOptional
                        />
                      </Grid>
                      <NumberInput
                        label="Requested Graduation Year"
                        value={regGradYear}
                        onChange={setRegGradYear}
                        min={2020}
                        max={2035}
                        isIntegerOnly
                      />
                    </VStack>
                  )}
                  <TextInput
                    label="Password (min 8 chars)"
                    type="password"
                    value={regPassword}
                    onChange={setRegPassword}
                    isRequired
                  />
                  <Button
                    label={submitting ? 'Creating account...' : 'Register & Continue'}
                    type="submit"
                    variant="primary"
                    width="100%"
                    isLoading={submitting}
                  />
                </VStack>
              </form>
            )}

            <Divider />

            <VStack gap={2}>
              <HStack gap={2} vAlign="center">
                <Icon icon={Sparkles} size="xsm" />
                <Text type="supporting" color="secondary">
                  Quick Demo Login (Seeded Accounts)
                </Text>
              </HStack>
              <Grid columns={{ minWidth: 160, max: 2, repeat: 'fit' }} gap={2}>
                {DEMO_ACCOUNTS.map(acc => (
                  <Button
                    key={acc.email}
                    label={acc.label}
                    variant="secondary"
                    size="sm"
                    isDisabled={submitting}
                    onClick={() => handleQuickLogin(acc.email, acc.pass)}
                  />
                ))}
              </Grid>
              <HStack gap={1} vAlign="center">
                <Icon icon={ShieldCheck} size="xsm" />
                <Text type="supporting" color="secondary">
                  JWT + Role-Based Access Control + Google OAuth Ready
                </Text>
              </HStack>
            </VStack>
          </VStack>
        </Card>
      </VStack>
    </Center>
  );
}
