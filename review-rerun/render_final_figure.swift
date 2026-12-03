import Foundation
import CoreGraphics
import CoreText
import ImageIO
import UniformTypeIdentifiers

let arguments = CommandLine.arguments
let source = URL(fileURLWithPath: arguments[1])
let output = URL(fileURLWithPath: arguments[2])
let data = try JSONSerialization.jsonObject(with: Data(contentsOf: source)) as! [String: Any]
let reviews = ["experiment_original", "reviewer_a", "reviewer_b"].map { data[$0] as! [String: [String: Any]] }
let models = ["GPT-6.1 Sol", "Sonnet 5.5", "3.8 Flash"]
let names = ["Original labels", "GPT reviewer", "Opus reviewer"]
let width = 1120.0
let height = 492.0
let scale = 2.0

func color(_ rgb: UInt32) -> CGColor {
    CGColor(red: Double(rgb >> 16) / 255, green: Double((rgb >> 8) & 255) / 255,
            blue: Double(rgb & 255) / 255, alpha: 1)
}

let ctx = CGContext(data: nil, width: Int(width * scale), height: Int(height * scale),
                    bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.scaleBy(x: scale, y: scale)
let ink = color(0x182635)
let muted = color(0x4b5a69)
let faint = color(0xdce4ea)
let white = color(0xffffff)
let series = [color(0x647189), color(0x086e93), color(0xa24724)]
ctx.setFillColor(white)
ctx.fill(CGRect(x: 0, y: 0, width: width, height: height))

func text(_ string: String, x: Double, y: Double, size: Double = 18,
          bold: Bool = false, tint: CGColor = ink, align: Double = 0) {
    let font = CTFontCreateWithName((bold ? "HelveticaNeue-Bold" : "HelveticaNeue") as CFString, size, nil)
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): tint
    ]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: string, attributes: attributes))
    let lineWidth = CTLineGetTypographicBounds(line, nil, nil, nil)
    ctx.textPosition = CGPoint(x: x - align * lineWidth, y: height - y - size * 0.76)
    CTLineDraw(line, ctx)
}

func line(_ x1: Double, _ y1: Double, _ x2: Double, _ y2: Double, _ tint: CGColor,
          weight: Double = 1, dashes: [CGFloat] = []) {
    ctx.setStrokeColor(tint)
    ctx.setLineWidth(weight)
    ctx.setLineDash(phase: 0, lengths: dashes)
    ctx.move(to: CGPoint(x: x1, y: height - y1))
    ctx.addLine(to: CGPoint(x: x2, y: height - y2))
    ctx.strokePath()
    ctx.setLineDash(phase: 0, lengths: [])
}

func mark(_ x: Double, _ y: Double, _ tint: CGColor, radius: Double = 5.5,
          empty: Bool = false, shape: Int = 0) {
    let rect = CGRect(x: x-radius, y: height-y-radius, width: 2*radius, height: 2*radius)
    let path = CGMutablePath()
    if shape == 1 {
        path.addRect(rect)
    } else if shape == 2 {
        path.move(to: CGPoint(x: rect.midX, y: rect.maxY))
        path.addLine(to: CGPoint(x: rect.maxX, y: rect.midY))
        path.addLine(to: CGPoint(x: rect.midX, y: rect.minY))
        path.addLine(to: CGPoint(x: rect.minX, y: rect.midY))
        path.closeSubpath()
    } else {
        path.addEllipse(in: rect)
    }
    ctx.setFillColor(empty ? white : tint)
    ctx.setStrokeColor(tint)
    ctx.setLineWidth(2)
    ctx.addPath(path)
    ctx.drawPath(using: .fillStroke)
}

func rate(_ values: [String: Any], _ condition: String) -> Double {
    return ((values[condition] as! [String: Any])["equivalent_rate"] as! Double) * 100
}

func xRate(_ rate: Double) -> Double { 170 + (rate-86)/12*358 }
func xDelta(_ value: Double) -> Double { 726 + (value+10)/14*353 }
let centers = [206.0, 275.0, 344.0]

text("Explanation stability after full re-labeling", x: 36, y: 27, size: 33, bold: true)
text("1,477 eligible same-answer pairs  ·  Question-weighted estimates", x: 38, y: 71, size: 20, tint: muted)
line(36, 107, 1083, 107, faint)
text("A   Equivalence by wording condition", x: 36, y: 127, size: 22, bold: true)
text("B   Change after paraphrasing", x: 590, y: 127, size: 22, bold: true)
line(559, 126, 559, 451, faint)

for tick in [86.0, 89, 92, 95, 98] {
    let x = xRate(tick)
    line(x, 171, x, 377, faint)
    text("\(Int(tick))%", x: x, y: 389, size: 17, tint: muted, align: 0.5)
}
for tick in [-10.0, -8, -6, -4, -2, 0, 2, 4] {
    let x = xDelta(tick)
    line(x, 171, x, 377, tick == 0 ? muted : faint,
         weight: tick == 0 ? 1.5 : 1, dashes: tick == 0 ? [4, 4] : [])
    let label = tick < 0 ? "−\(Int(-tick))" : (tick > 0 ? "+\(Int(tick))" : "0")
    text(label, x: x, y: 389, size: 17, tint: muted, align: 0.5)
}

for (i, model) in models.enumerated() {
    let cy = centers[i]
    text(model, x: 36, y: cy - 9, size: 18)
    text(model, x: 590, y: cy - 9, size: 18)
    for j in [1, 2] {
        let values = reviews[j][model]!
        let repeatRate = xRate(rate(values, "repeat"))
        let paraphraseRate = xRate(rate(values, "paraphrase"))
        let y = cy + (j == 1 ? -11.0 : 11.0)
        line(repeatRate, y, paraphraseRate, y, series[j], weight: 2)
        mark(repeatRate, y, series[j], radius: 6, empty: true)
        mark(paraphraseRate, y, series[j], radius: 4.5)
    }
    for j in [0, 1, 2] {
        let value = reviews[j][model]!["paraphrase_minus_repeat_pp"] as! Double
        let y = cy + Double(j-1)*17
        let x = xDelta(value)
        mark(x, y, series[j], radius: 5, shape: j)
        let sign = value < 0 ? "−" : "+"
        text(sign + String(format: "%.1f", abs(value)), x: x + (value < 0 ? -10 : 10), y: y - 6.5, size: 15, tint: series[j], align: value < 0 ? 1 : 0)
    }
}

mark(176, 423, muted, radius: 5, empty: true)
text("Repeat", x: 187, y: 416, size: 16, tint: muted)
mark(275, 423, muted, radius: 4.5)
text("Paraphrase", x: 286, y: 416, size: 16, tint: muted)
text("Paraphrase minus repeat (percentage points)", x: 900, y: 416, size: 17, tint: muted, align: 0.5)

for (j, x) in [170.0, 335, 490].enumerated() {
    mark(x, 462, series[j], radius: 5, shape: j)
    text(names[j], x: x + 12, y: 454, size: 17, tint: series[j])
}
text("GPT and Opus rated the same pairs independently.", x: 1080, y: 456, size: 15, tint: muted, align: 1)

let destination = CGImageDestinationCreateWithURL(output as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(destination, ctx.makeImage()!, nil)
guard CGImageDestinationFinalize(destination) else { fatalError("Could not write chart") }
