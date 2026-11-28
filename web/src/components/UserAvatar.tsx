import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { fetchUserAvatarBlob } from '@/lib/api';
import { cn } from '@/lib/utils';

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

const SIZES = {
  sm: 'h-7 w-7 text-[11px]',
  md: 'h-9 w-9 text-xs',
  lg: 'h-20 w-20 text-xl',
} as const;

/** Displays the user's uploaded photo (fetched with Bearer auth) or falls back cleanly to initials. */
export function UserAvatar({
  userId,
  fullName,
  hasAvatar,
  avatarVersion,
  size = 'md',
  className,
}: {
  userId?: number | null;
  fullName?: string | null;
  hasAvatar?: boolean;
  avatarVersion?: string | null;
  size?: keyof typeof SIZES;
  className?: string;
}) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null);

  const { data: blob } = useQuery({
    queryKey: ['user-avatar', userId, avatarVersion ?? null],
    queryFn: () => fetchUserAvatarBlob(userId!),
    enabled: Boolean(userId && hasAvatar),
    staleTime: 10 * 60 * 1000,
    retry: false,
  });

  useEffect(() => {
    if (!blob) {
      setObjectUrl(null);
      return;
    }
    const url = URL.createObjectURL(blob);
    setObjectUrl(url);
    return () => {
      URL.revokeObjectURL(url);
    };
  }, [blob]);

  const label = fullName ? initials(fullName) : '?';

  if (hasAvatar && objectUrl) {
    return (
      <img
        src={objectUrl}
        alt={fullName ?? 'Profile photo'}
        className={cn(
          'shrink-0 rounded-full object-cover ring-1 ring-border',
          SIZES[size],
          className,
        )}
      />
    );
  }

  return (
    <span
      className={cn(
        'grid shrink-0 place-items-center rounded-full bg-brand-soft font-semibold text-brand-strong ring-1 ring-sidebar-fg/10',
        SIZES[size],
        className,
      )}
    >
      {label || '?'}
    </span>
  );
}
