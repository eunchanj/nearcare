# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a documentation repository for **NearCare (니어케어)**, a Seoul AI Hackathon 2025 project submission. The project proposes an AI-powered health platform that uses smartphone-based urine analysis to provide accessible health monitoring for vulnerable populations.

## Repository Structure

This repository contains project documentation and design assets rather than source code:

- `nearcare_documentation1.pdf` - Complete Korean project proposal (124KB)
- `nearcare_logo.png` - Project logo (247KB)
- `nearcare_UX.png` - UX design mockup (147KB)

## Project Concept

**Target**: Medical vulnerable populations (elderly living alone, disabled individuals, rural residents, immigrants)

**Core Technology Stack** (as proposed):
1. **Smartphone-based urine scanning** - Computer vision and digital colorimetry for urine test strip analysis
2. **AI estimation model** - Machine learning to predict blood-level indicators (eGFR, HbA1c, CRP, PSA) from urine analysis
3. **Vulnerable population-friendly UX** - Large fonts, high contrast, voice guidance, offline mode
4. **Healthcare provider dashboard** - Integration with medical workflows, FHIR/HL7 standards

## Key Features (from proposal)

- Non-invasive, low-cost health monitoring
- Offline capability for areas with poor connectivity
- Integration with telemedicine and home nursing workflows
- Privacy-first design with data governance
- Personalized health insights and lifestyle coaching

## Development Notes

This appears to be in the conceptual/planning phase. If implementing the actual platform, consider:

- Mobile app development (React Native/Flutter for cross-platform)
- Computer vision pipeline for urine test strip analysis
- ML model training for health indicator prediction
- Healthcare data compliance (HIPAA, K-ISMS if in Korea)
- Integration with existing healthcare systems

## Hackathon Context

- **Event**: 2025 Seoul AI Hackathon
- **Category**: 약자와의 동행을 통한 상생도시 (Inclusive City Through Solidarity with the Vulnerable)
- **Team**: 니어케어 (NearCare)