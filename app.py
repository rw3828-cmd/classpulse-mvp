import os
import uuid
import urllib.error
import streamlit as st
from analysis import LABELS, MIN_BATCH, NOTES, analyze, groups, reflections, response_for

st.set_page_config(page_title='ClassPulse · Reflection review', page_icon='◒', layout='centered')
state = st.session_state
if 'rows' not in state:
    state.rows = reflections()
    state.reviews = {}
    state.runs = {}

st.caption('EMERGING TECHNOLOGIES  /  TEAM 2')
st.title('ClassPulse')
view = st.radio('Workspace', ['Faculty review', 'Student reflection'], horizontal=True,
                label_visibility='collapsed')
st.divider()
topic = st.selectbox('Lesson topic', list(NOTES))
note = NOTES[topic]

if view == 'Student reflection':
    st.subheader('What stayed with you?')
    st.write('Use fictional examples only. Leave out names and identifying details. The instructor can see excerpts when reviewing the lesson.')
    with st.form('new_reflection', clear_on_submit=True):
        interest = st.text_area('What did you find interesting?', max_chars=450)
        confusion = st.text_area('What was confusing or needs more detail?', max_chars=450)
        application = st.text_area('What was hard to apply? (optional)', max_chars=450)
        submit = st.form_submit_button('Submit reflection', type='primary')
    if submit:
        message = ' '.join(x.strip() for x in (interest, confusion, application) if x.strip())
        if message:
            state.rows.append({'id': 'F-' + uuid.uuid4().hex[:8], 'topic': topic, 'text': message})
            st.success('Reflection added. Open Faculty review to inspect the updated batch.')
        else:
            st.warning('Write a response to at least one prompt.')
    st.caption('This classroom demonstration keeps new entries in the current session.')
    st.stop()

st.subheader('Before the next class')
st.write(note['note'])
engines = ['Local classifier']
if os.getenv('ANTHROPIC_API_KEY') and os.getenv('ANTHROPIC_MODEL'):
    engines.append('Claude structured')
engine = st.selectbox('Analysis method', engines)
rows = [r for r in state.rows if r['topic'] == topic]
batch = tuple(r['id'] for r in rows)
key = (topic, engine, batch)
if engine == 'Claude structured' and key not in state.runs:
    if not st.button('Send this fictional batch to Claude'):
        st.stop()
if key not in state.runs:
    try:
        state.runs[key] = analyze(rows, engine)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        st.error(f'Analysis could not finish. {exc}')
        st.stop()
evidence = state.runs[key]
findings = groups(rows, evidence)
matched = {e['id'] for e in evidence}
a, b, c = st.columns(3)
a.metric('Reflections', len(rows))
b.metric('Recurring issues', len(findings))
c.metric('Insufficient evidence', len(rows) - len(matched))
st.caption('Counts are submissions. One reflection can support more than one issue.')
if not findings:
    st.info('No repeated issue to show. Display requires five submissions in a topic and two supporting reflections per issue.')
for label, items in findings.items():
    ident = (key, label)
    stem = f'{topic}/{engine}/{len(rows)}/{label}/'
    review = state.reviews.get(ident, {})
    status = {'Accept': 'Accepted', 'Edit': 'Edited', 'Dismiss': 'Dismissed'}.get(review.get('decision'), 'Needs review')
    with st.container(border=True):
        st.caption(f"{len(items)} OF {len(rows)} REFLECTIONS  ·  {status.upper()}")
        st.subheader(LABELS[label])
        st.write(response_for(topic, label))
        st.caption('Read the excerpts before deciding whether the same teaching change fits them.')
        with st.expander('Evidence and faculty decision'):
            for item in items:
                st.caption(item['id'])
                st.text(item['quote'])
            with st.form(stem + 'review'):
                action = st.text_area('Teaching response', review.get('action', response_for(topic, label)))
                question = st.text_input('Follow-up question', review.get('question', note['question']))
                approved = st.checkbox('Approve this follow-up question', review.get('approved', False))
                decision = st.radio('Decision', ['Accept', 'Edit', 'Dismiss'],
                    index=['Accept','Edit','Dismiss'].index(review.get('decision', 'Accept')), horizontal=True)
                save = st.form_submit_button('Save decision')
            if save:
                if decision != 'Dismiss' and (not action.strip() or (approved and not question.strip())):
                    st.warning('Enter a teaching response and any approved question.')
                else:
                    state.reviews[ident] = dict(decision=decision, action=action.strip(), question=question.strip(),
                                                approved=approved and decision != 'Dismiss')
                    st.rerun()
        if review and review['decision'] != 'Dismiss':
            st.write('**Faculty response**', review['action'])
            if review['approved']:
                st.write('**Approved question**', review['question'])
if len(rows) >= MIN_BATCH:
    with st.expander('Reflections with insufficient evidence'):
        for r in rows:
            if r['id'] not in matched:
                st.caption(r['id'])
                st.text(r['text'])
st.caption('Fictional data · Session-only review · For lesson planning')
