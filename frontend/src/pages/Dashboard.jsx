

import React, { useState } from 'react';
import IntersectionMap from '../components/IntersectionMap';
import AtspmAnalysis from '../components/AtspmAnalysis';
import './Dashboard.css';

function Dashboard() {
  
  const [selectedIntersection, setSelectedIntersection] = useState(null);
  
  const [rankingLosData, setRankingLosData] = useState(null);

  return (
    <div className="dashboard-page">
      <header className="dashboard-header">
        <h1>Traffic Digital Twin</h1>
        <p>Smart Traffic Analytics & Management Hub</p>
      </header>

      <nav className="dashboard-nav">
        <ul>
          <li><a href="#intersections">Intersections Map</a></li>
          <li>
            <a href="#atspm-analysis">ATSPM Analysis</a>
          </li>
        </ul>
      </nav>

      <main className="dashboard-main">
        <section id="intersections" className="intersections-section">
          <IntersectionMap
            selectedIntersection={selectedIntersection}
            onIntersectionChange={setSelectedIntersection}
            rankingLosData={rankingLosData}
          />
        </section>

        <section id="atspm-analysis">
          <AtspmAnalysis
            selectedIntersection={selectedIntersection}
            onRankingResult={setRankingLosData}
          />
        </section>
      </main>

      <footer className="dashboard-footer">
        <p>&copy; 2026 University of Florida. All rights reserved.</p>
      </footer>
    </div>
  );
}

export default Dashboard;
