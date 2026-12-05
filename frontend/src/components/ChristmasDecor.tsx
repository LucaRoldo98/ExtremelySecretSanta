export default function ChristmasDecor() {
  return (
    <>
      <div className="light-strand" aria-hidden="true">
        {Array.from({ length: 9 }, (_, index) => (
          <span className="light" key={index} />
        ))}
      </div>
      <div className="gift-decoration" aria-hidden="true">
        <span className="gift-lid" />
        <span className="gift-box" />
        <span className="gift-ribbon gift-ribbon-vertical" />
        <span className="gift-ribbon gift-ribbon-horizontal" />
        <span className="gift-bow gift-bow-left" />
        <span className="gift-bow gift-bow-right" />
      </div>
    </>
  );
}
