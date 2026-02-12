'use client';

export function BackgroundImage({ imageUrl }: { imageUrl: string }) {
  return (
    <div className='pointer-events-none fixed inset-0 z-0'>
      <div
        className='absolute inset-0'
        style={{
          backgroundImage: `url(${imageUrl})`,
          backgroundSize: 'cover',
          backgroundPosition: 'center',
          filter: 'blur(40px) brightness(0.3) saturate(0.6)',
        }}
      />
      <div
        className='absolute inset-0'
        style={{
          background:
            'linear-gradient(180deg, rgba(10, 10, 15, 0.9) 0%, rgba(10, 10, 15, 0.7) 50%, rgba(10, 10, 15, 0.95) 100%)',
        }}
      />
    </div>
  );
}
