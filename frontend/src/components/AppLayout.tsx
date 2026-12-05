import type { ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AppShell } from '@astryxdesign/core/AppShell';
import { Badge } from '@astryxdesign/core/Badge';
import { Button } from '@astryxdesign/core/Button';
import { Icon } from '@astryxdesign/core/Icon';
import { IconButton } from '@astryxdesign/core/IconButton';
import { NavIcon } from '@astryxdesign/core/NavIcon';
import { SideNav, SideNavItem, SideNavSection } from '@astryxdesign/core/SideNav';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Text } from '@astryxdesign/core/Text';
import { Token } from '@astryxdesign/core/Token';
import { TopNav, TopNavHeading } from '@astryxdesign/core/TopNav';
import {
  Bell,
  Briefcase,
  Building2,
  CalendarClock,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  UserCheck,
} from 'lucide-react';
import { api, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { NotificationItem } from '@/types';

interface AppLayoutProps {
  children: ReactNode;
  colorMode: 'light' | 'dark';
  onToggleColorMode: () => void;
}

export function AppLayout({ children, colorMode, onToggleColorMode }: AppLayoutProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const { data: notifications = [] } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => {
      const res = await api.get('/notifications/');
      return unwrapResults<NotificationItem>(res.data);
    },
    enabled: Boolean(user),
    refetchInterval: 30000,
  });

  const unreadCount = notifications.filter(n => !n.is_read).length;
  const role = user?.role ?? 'STUDENT';
  const isAdminOrOfficer = role === 'SUPER_ADMIN' || role === 'PLACEMENT_OFFICER';
  const isStudent = role === 'STUDENT';

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <AppShell
      contentPadding={6}
      height="fill"
      topNav={
        <TopNav
          label="AI CareerBridge navigation"
          heading={
            <TopNavHeading
              heading="AI CareerBridge"
              logo={<NavIcon icon={<Icon icon={GraduationCap} size="sm" />} />}
            />
          }
          endContent={
            <HStack gap={2} vAlign="center">
              <Token label={role.replace('_', ' ')} size="sm" />
              <IconButton
                icon={<Icon icon={Bell} size="sm" />}
                label="Notifications"
                variant="ghost"
                size="sm"
                tooltip="Notifications & Reports"
                onClick={() => navigate('/reports')}
              />
              {unreadCount > 0 && <Badge label={unreadCount} variant="info" />}
              <IconButton
                icon={<Icon icon={colorMode === 'dark' ? Sun : Moon} size="sm" />}
                label="Toggle theme"
                variant="ghost"
                size="sm"
                tooltip={colorMode === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
                onClick={onToggleColorMode}
              />
              <Text type="supporting" color="secondary">
                {user?.full_name || user?.username}
              </Text>
              <Button
                label="Logout"
                icon={<Icon icon={LogOut} size="sm" />}
                variant="secondary"
                size="sm"
                onClick={handleLogout}
              />
            </HStack>
          }
        />
      }
      sideNav={
        <SideNav collapsible>
          <SideNavSection title="Core Workspace">
            <SideNavItem
              label="Dashboard"
              icon={LayoutDashboard}
              isSelected={location.pathname === '/'}
              onClick={() => navigate('/')}
            />
            <SideNavItem
              label="Jobs & Openings"
              icon={Briefcase}
              isSelected={location.pathname === '/jobs'}
              onClick={() => navigate('/jobs')}
            />
            <SideNavItem
              label="Placement Drives"
              icon={CalendarClock}
              isSelected={location.pathname === '/drives'}
              onClick={() => navigate('/drives')}
            />
            <SideNavItem
              label="Companies"
              icon={Building2}
              isSelected={location.pathname === '/companies'}
              onClick={() => navigate('/companies')}
            />
            <SideNavItem
              label="Applications & Interviews"
              icon={UserCheck}
              isSelected={location.pathname === '/applications'}
              onClick={() => navigate('/applications')}
            />
          </SideNavSection>

          {isStudent && (
            <SideNavSection title="Student Career Suite">
              <SideNavItem
                label="Profile & Resumes"
                icon={FileText}
                isSelected={location.pathname === '/resume-skills'}
                onClick={() => navigate('/resume-skills')}
              />
              <SideNavItem
                label="AI Career Studio"
                icon={Sparkles}
                isSelected={location.pathname === '/ai-studio'}
                onClick={() => navigate('/ai-studio')}
              />
            </SideNavSection>
          )}

          <SideNavSection title="Analytics & Governance">
            <SideNavItem
              label="Reports & Notifications"
              icon={Bell}
              isSelected={location.pathname === '/reports'}
              endContent={unreadCount > 0 ? <Badge label={unreadCount} /> : undefined}
              onClick={() => navigate('/reports')}
            />
            {isAdminOrOfficer && (
              <SideNavItem
                label="Admin & Student Directory"
                icon={ShieldCheck}
                isSelected={location.pathname === '/admin-portal'}
                onClick={() => navigate('/admin-portal')}
              />
            )}
          </SideNavSection>
        </SideNav>
      }
    >
      <VStack gap={6}>{children}</VStack>
    </AppShell>
  );
}
