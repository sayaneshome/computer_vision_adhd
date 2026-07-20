import React from 'react'
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Linking } from 'react-native'
import { C, catStyle, scoreColor, FEATURE_LABEL } from '../theme'
import { api } from '../api'

export default function Results({ result, onRestart }) {
  const { risk, features, session_id, mode } = result
  const cat = catStyle(risk.category)
  const color = scoreColor(risk.composite_score)

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={s.wrap}>
      <Text style={s.h1}>Screening result</Text>

      <View style={s.hero}>
        <View style={[s.gauge, { borderColor: color }]}>
          <Text style={[s.gaugeVal, { color }]}>{Math.round(risk.composite_score)}</Text>
          <Text style={s.gaugeOf}>/ 100</Text>
        </View>
        <View style={{ flex: 1 }}>
          <View style={[s.badge, { backgroundColor: cat.color + '22', borderColor: cat.color + '55' }]}>
            <Text style={{ color: cat.color, fontWeight: '700' }}>{cat.label}</Text>
          </View>
          <Text style={s.meta}>
            {risk.n_valid_features}/7 biomarkers ·{' '}
            {risk.model_used === 'ensemble' ? 'ML ensemble' : 'rule-based'} ·{' '}
            {mode === 'demo' ? 'demo' : 'live'}
          </Text>
        </View>
      </View>

      <View style={s.card}>
        <Text style={s.h2}>Biomarker breakdown</Text>
        {risk.feature_insights.map((ins) => {
          const strong = Math.abs(ins.z_score) > 1
          return (
            <View key={ins.name} style={s.featRow}>
              <Text style={s.featName}>{FEATURE_LABEL[ins.name] || ins.name}</Text>
              <Text style={s.featVal}>{features[ins.name] == null ? '—' : Number(ins.value).toFixed(3)}</Text>
              <Text style={[s.featZ, { color: strong ? C.orange : C.green }]}>
                z {ins.z_score.toFixed(2)}
              </Text>
            </View>
          )
        })}
      </View>

      <TouchableOpacity style={s.btn} onPress={() => Linking.openURL(api.reportUrl(session_id))}>
        <Text style={s.btnText}>⬇ Open PDF report</Text>
      </TouchableOpacity>
      <TouchableOpacity style={[s.btn, s.secondary]} onPress={onRestart}>
        <Text style={[s.btnText, { color: C.ink }]}>New session</Text>
      </TouchableOpacity>

      <View style={s.disclaimer}>
        <Text style={s.disclaimerText}>
          Not a diagnosis. On the current small training set the ML ensemble is illustrative.
          Consult a licensed clinician for evaluation.
        </Text>
      </View>
    </ScrollView>
  )
}

const s = StyleSheet.create({
  wrap: { padding: 22, paddingTop: 64, paddingBottom: 60 },
  h1: { color: C.ink, fontSize: 26, fontWeight: '800', marginBottom: 18 },
  h2: { color: C.ink, fontSize: 18, fontWeight: '700', marginBottom: 12 },
  hero: { flexDirection: 'row', alignItems: 'center', gap: 18 },
  gauge: { width: 110, height: 110, borderRadius: 55, borderWidth: 6, alignItems: 'center', justifyContent: 'center', backgroundColor: C.panel },
  gaugeVal: { fontSize: 34, fontWeight: '800' },
  gaugeOf: { color: C.muted, fontSize: 11 },
  badge: { alignSelf: 'flex-start', borderWidth: 1, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 5 },
  meta: { color: C.muted, fontSize: 13, marginTop: 10, lineHeight: 19 },
  card: { backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, borderRadius: 16, padding: 18, marginTop: 22 },
  featRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomColor: C.line, borderBottomWidth: 1 },
  featName: { color: C.ink, fontSize: 14, flex: 1 },
  featVal: { color: C.muted, fontSize: 14, width: 66, textAlign: 'right' },
  featZ: { fontSize: 13, width: 66, textAlign: 'right' },
  btn: { backgroundColor: C.accent, borderRadius: 12, paddingVertical: 14, alignItems: 'center', marginTop: 18 },
  secondary: { backgroundColor: C.panel2, borderColor: C.line, borderWidth: 1 },
  btnText: { color: '#fff', fontSize: 15, fontWeight: '700' },
  disclaimer: { borderLeftColor: C.amber, borderLeftWidth: 3, backgroundColor: 'rgba(245,185,64,0.08)', padding: 14, borderRadius: 8, marginTop: 26 },
  disclaimerText: { color: '#e7cf9a', fontSize: 13, lineHeight: 19 },
})
