// The picture on the first screen, from the cover of our slides: a page stands on ideas, and one of them is missing.

// Lines of text on the page. Each has a place from the back edge to the front edge, and a start and an end.
const LINES = [[.11, .12, .87], [.18, .1, .78], [.26, .1, .7], [.34, .1, .6], [.62, .1, .86], [.7, .12, .76], [.78, .12, .7], [.86, .12, .55]]
const onPage = (across: number, along: number) => `${1108 + 217 * along - 288 * across} ${101 + 126 * along + 167 * across}`

export function Stack() {
  return (
    <svg className="stack" viewBox="782 88 800 700" role="img" aria-label="A page of a paper stands on three ideas: attention, queries, keys and values, and the dot product. A fourth idea, softmax, is missing.">
      <path className="guide" d="M820 268V505M1036 399V730M1325 227V470" />

      <path className="missing" d="M820 509 899 463 1116 588 1036 634ZM820 509V609L1036 733 1116 688V588M1036 634V733" />

      <path className="top" d="M1166 467 1246 421 1325 467 1246 513Z" /><path className="left" d="M1166 467 1246 513V612L1166 566Z" /><path className="right" d="M1246 513 1325 467V567L1246 612Z" />
      <path className="top" d="M1061 527 1141 481 1220 527 1141 573Z" /><path className="left" d="M1061 527 1141 573V673L1061 627Z" /><path className="right" d="M1141 573 1220 527V627L1141 673Z" />
      <path className="top" d="M820 380 1108 213 1325 338 1036 505Z" /><path className="left" d="M820 380 1036 505V541L820 417Z" /><path className="right" d="M1036 505 1325 338V375L1036 541Z" />

      <path className="edge" d="M820 268 1036 393 1325 227V234L1036 400 820 275Z" />
      <path className="page-top" d="M820 268 1108 101 1325 227 1036 394Z" />
      {LINES.map(([across, from, to]) => <path key={across} className="text-line" d={`M${onPage(across, from)} L${onPage(across, to)}`} />)}
      <path className="marked" d={`M${onPage(.42, .05)} L${onPage(.42, .95)} L${onPage(.55, .95)} L${onPage(.55, .05)}Z`} />
      <path className="text-line light" d={`M${onPage(.485, .12)} L${onPage(.485, .82)}`} />

      <path className="pointer" d="M1262 262H1346M1281 381H1346M1288 536H1346M1187 604 1234 637H1346" />
      {[[1262, 262], [1281, 381], [1288, 536], [1187, 604]].map(([x, y]) => <circle key={y} className="dot" cx={x} cy={y} r={5} />)}
      <text x={1356} y={270}>The page you’re<tspan x={1356} dy="1.15em">stuck on</tspan></text>
      <text x={1356} y={389}>Attention</text>
      <text x={1356} y={530}>Queries, keys<tspan x={1356} dy="1.15em">and values</tspan></text>
      <text x={1356} y={645}>Dot product</text>

      <path className="marker" pathLength={1} d="M835 530C890 470 1010 462 1090 520 1165 575 1155 670 1060 710 960 748 830 720 798 640 775 575 850 490 985 480" />
      <text className="hand" x={1100} y={765}>softmax is missing!</text>
    </svg>
  )
}
