#version 440
// The split pill's one body (SplitPill.qml, KTD5): the smooth-min union of two
// rounded rects. `blend` is 0 at rest, so the capsules are exact; while they
// pull apart it bridges them with a neck that thins and breaks.
// Recompile after editing (see SplitPill.qml).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float blend;   // px
    float edge;    // one device pixel, in px
    vec2 size;     // item size, px
    vec4 a;        // x, y, width, height
    vec4 b;
    vec4 fill;     // premultiplied
};

// Signed distance to a rect with fully round ends.
float capsule(vec2 p, vec4 r) {
    vec2 half_ = r.zw * 0.5;
    float radius = min(half_.x, half_.y);
    vec2 q = abs(p - r.xy - half_) - half_ + radius;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

void main() {
    vec2 p = qt_TexCoord0 * size;
    float da = capsule(p, a);
    float db = capsule(p, b);
    float d = min(da, db);
    if (blend > 0.0) {
        float h = max(blend - abs(da - db), 0.0) / blend;
        d -= h * h * blend * 0.25;
    }
    fragColor = fill * clamp(0.5 - d / edge, 0.0, 1.0) * qt_Opacity;
}
