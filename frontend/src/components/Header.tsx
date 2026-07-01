'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/auth-context';

export default function Header() {
  const router = useRouter();
  const { user, isAuthenticated, isAdmin, isAnalystOrAbove, logout, initialising } = useAuth();

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <header className="border-b bg-white shadow-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-6">
          <Link href="/" className="text-xl font-semibold text-blue-600">
            Invoice Matcher Pro
          </Link>

          {/* Nav links — visible when authenticated */}
          {isAuthenticated && (
            <nav className="hidden items-center gap-4 sm:flex">
              <Link
                href="/"
                className="text-sm font-medium text-gray-600 hover:text-gray-900"
              >
                Dashboard
              </Link>
              {isAnalystOrAbove && (
                <Link
                  href="/requests/new"
                  className="text-sm font-medium text-gray-600 hover:text-gray-900"
                >
                  New Request
                </Link>
              )}
              {isAuthenticated && (
                <Link
                  href="/tools/sticker-grid"
                  className="text-sm font-medium text-gray-600 hover:text-gray-900"
                >
                  Sticker Grid
                </Link>
              )}
              {isAdmin && (
                <Link
                  href="/users"
                  className="text-sm font-medium text-gray-600 hover:text-gray-900"
                >
                  Users
                </Link>
              )}
            </nav>
          )}
        </div>

        <div className="flex items-center gap-3">
          {initialising ? (
            <span className="text-sm text-gray-400">…</span>
          ) : isAuthenticated && user ? (
            <>
              <span className="hidden text-sm text-gray-500 sm:inline">
                {user.email}
              </span>
              <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-700">
                {user.role}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Sign Out
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
