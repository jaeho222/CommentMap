/** 유튜브 썸네일. 지워진 영상이면 회색 바탕만 남는다. */
export default function Thumb({ videoId, className = "" }: { videoId: string; className?: string }) {
  return (
    <span
      aria-hidden
      className={`block aspect-video shrink-0 rounded bg-panel bg-cover bg-center ${className}`}
      style={{ backgroundImage: `url(https://i.ytimg.com/vi/${encodeURIComponent(videoId)}/mqdefault.jpg)` }}
    />
  );
}
