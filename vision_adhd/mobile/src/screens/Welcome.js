import React, { useState } from 'react'
import { View, Text, TouchableOpacity, StyleSheet, ScrollView, Switch } from 'react-native'
import { C } from '../theme'

export default function Welcome({ mlLoaded, onStart }) {
  const [useCamera, setUseCamera] = useState(true)
  const [adhd, setAdhd] = useState(false)

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={s.wrap}>
      <View style={s.brandRow}>
        <View style={s.logo}><Text style={{ fontSize: 16 }}>◎</Text></View>
        <Text style={s.brand}>NeuroGaze</Text>
      </View>

      <Text style={s.h1}>Attention Screening</Text>
      <Text style={s.lead}>
        A five-task eye-tracking session (~3–4 min) measuring seven attention biomarkers —
        fixation stability, saccadic control, reaction-time variability, distractibility and
        smooth-pursuit tracking — combined into one screening score.
      </Text>

      <View style={s.card}>
        <View style={s.rowBetween}>
          <View style={{ flex: 1, paddingRight: 12 }}>
            <Text style={s.optTitle}>Show front camera</Text>
            <Text style={s.optSub}>Displays your camera during tasks for framing. Gaze is
              estimated on-device (simplified prototype model).</Text>
          </View>
          <Switch value={useCamera} onValueChange={setUseCamera}
            trackColor={{ true: C.accent, false: C.line }} />
        </View>

        <View style={[s.rowBetween, { marginTop: 16 }]}>
          <View style={{ flex: 1, paddingRight: 12 }}>
            <Text style={s.optTitle}>Simulate ADHD-like gaze</Text>
            <Text style={s.optSub}>Noisier, less attentive gaze so you can see how the
              biomarkers and score respond.</Text>
          </View>
          <Switch value={adhd} onValueChange={setAdhd}
            trackColor={{ true: C.accent, false: C.line }} />
        </View>
      </View>

      <TouchableOpacity style={s.btn} onPress={() => onStart({ useCamera, adhd })}>
        <Text style={s.btnText}>Start session →</Text>
      </TouchableOpacity>

      <Text style={s.tag}>{mlLoaded ? 'ML ensemble active' : 'Rule-based scoring'}</Text>

      <View style={s.disclaimer}>
        <Text style={s.disclaimerText}>
          This is an automated screening prototype and not a medical device or diagnosis.
          Consult a licensed clinician for any evaluation of attention or ADHD.
        </Text>
      </View>
    </ScrollView>
  )
}

const s = StyleSheet.create({
  wrap: { padding: 22, paddingTop: 64, paddingBottom: 60 },
  brandRow: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 22 },
  logo: { width: 30, height: 30, borderRadius: 9, backgroundColor: '#3f5fd6', alignItems: 'center', justifyContent: 'center' },
  brand: { color: C.ink, fontSize: 18, fontWeight: '700' },
  h1: { color: C.ink, fontSize: 28, fontWeight: '800', marginBottom: 10 },
  lead: { color: C.muted, fontSize: 15, lineHeight: 22 },
  card: { backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, borderRadius: 16, padding: 18, marginTop: 22 },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  optTitle: { color: C.ink, fontSize: 15, fontWeight: '600' },
  optSub: { color: C.muted, fontSize: 13, lineHeight: 18, marginTop: 3 },
  btn: { backgroundColor: C.accent, borderRadius: 12, paddingVertical: 15, alignItems: 'center', marginTop: 24 },
  btnText: { color: '#fff', fontSize: 16, fontWeight: '700' },
  tag: { color: C.muted, fontSize: 12, textAlign: 'center', marginTop: 12 },
  disclaimer: { borderLeftColor: C.amber, borderLeftWidth: 3, backgroundColor: 'rgba(245,185,64,0.08)', padding: 14, borderRadius: 8, marginTop: 26 },
  disclaimerText: { color: '#e7cf9a', fontSize: 13, lineHeight: 19 },
})
