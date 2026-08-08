import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import HomePage from '../page';

describe('HomePage', () => {
  it('renders the DoneAI brand', () => {
    render(<HomePage />);
    expect(screen.getByText('DoneAI')).toBeInTheDocument();
  });

  it('renders the hero headline', () => {
    render(<HomePage />);
    expect(screen.getByText(/Turn any goal into an/)).toBeInTheDocument();
    expect(screen.getByText(/executable plan/)).toBeInTheDocument();
  });

  it('renders the supporting text', () => {
    render(<HomePage />);
    expect(screen.getByText(/Complete one task at a time/)).toBeInTheDocument();
    expect(screen.getByText(/All without an account/)).toBeInTheDocument();
  });

  it('renders CTA linking to /create', () => {
    render(<HomePage />);
    const link = screen.getByRole('link', { name: /Start a project/ });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute('href', '/create');
  });

  it('renders three feature cards', () => {
    render(<HomePage />);
    expect(screen.getByText('Plan')).toBeInTheDocument();
    expect(screen.getByText('Execute')).toBeInTheDocument();
    expect(screen.getByText('Improve')).toBeInTheDocument();
  });

  it('renders the projects section heading', () => {
    render(<HomePage />);
    expect(screen.getByText('Your Projects')).toBeInTheDocument();
  });

  it('renders the footer with privacy link', () => {
    render(<HomePage />);
    expect(screen.getByText(/No accounts/)).toBeInTheDocument();
    expect(screen.getByText('Privacy policy')).toBeInTheDocument();
  });

  it('has exactly one h1', () => {
    render(<HomePage />);
    const headings = screen.getAllByRole('heading', { level: 1 });
    expect(headings).toHaveLength(1);
  });
});
